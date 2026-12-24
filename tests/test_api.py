import json
import unittest
from unittest.mock import Mock
from backend.api import Service, respond
from backend.access import Actor, Denied
from backend.store import Memory
from test_reports import classroom,teacher


class Routes(unittest.TestCase):
    def setUp(self):
        self.db = classroom(Memory())
        self.service = Service(self.db, answer=Mock(return_value={'answer':'demo','sources':[]}))
        self.a = Actor('a')
        self.q = dict(course='net',question='DNS',requestId='one')

    def call(self, route='ask', data=None, who=None):
        return self.service.call(who or self.a,route,self.q if data is None else data)

    def test_chat_isolation(self):
        self.call()
        self.assertEqual(self.call('history',{'course':'net'},Actor('b')),[])
        self.assertEqual(len(self.call('history',{'course':'net'})),1)

    def test_no_teacher_raw_chat(self):
        with self.assertRaises(Denied):
            self.call('history',{'course':'net'},teacher)

    def test_own_history_only(self):
        with self.assertRaises(ValueError):
            self.call('history',{'course':'net','sub':'a'},Actor('b'))

    def test_student_no_roster(self):
        with self.assertRaises(Denied):
            self.call('roster',{'course':'net'})

    def test_roster_projection(self):
        self.db.put('class:net','member:a',{'phone':'secret'})
        rows = self.call('roster',{'course':'net'},teacher)
        self.assertEqual(len(rows),3)
        self.assertNotIn('secret', str(rows))

    def test_idempotency(self):
        self.call()
        self.call()
        self.service.answer.assert_called_once()

    def test_duplicate_with_changed_question(self):
        self.call()
        with self.assertRaises(ValueError):
            self.call(data=dict(self.q,question='different'))

    def test_unauthorized_course_before_retrieval(self):
        with self.assertRaises(Denied):
            self.call(data=dict(self.q,course='other'))
        self.service.answer.assert_not_called()

    def test_excessive_input(self):
        with self.assertRaises(ValueError):
            self.call(data=dict(self.q,question='.'*2001))

    def test_safe_errors(self):
        for error, status in [(ValueError(),400),(Denied(),403),(TimeoutError(),503),
                              (RuntimeError('secret'),500)]:
            res = respond(Mock(side_effect=error))
            self.assertEqual(res['statusCode'], status)
            self.assertNotIn('secret',res['body'])

    def test_no_logs_of_questions(self):
        with self.assertLogs(level='WARNING') as logs:
            respond(Mock(side_effect=RuntimeError('private data')))
        self.assertNotIn('private data',str(logs.output))

    def test_no_client_timestamp(self):
        with self.assertRaises(ValueError):
            self.call(data=dict(self.q,day='2025-01-01'))
