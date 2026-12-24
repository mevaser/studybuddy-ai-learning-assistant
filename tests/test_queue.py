import json
import unittest
from unittest.mock import Mock
from backend.store import Memory
from backend.events import relay, consume


def record(n, pk='chat:net:a'):
    return dict(eventName='INSERT',dynamodb=dict(SequenceNumber=str(n),Keys={
        'pk':{'S':pk}, 'sk':{'S':str(n)}}))


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.db = Memory()
        self.db.submit('net','a','1',dict(day='2025-04-01',question='private',answer='private'))
        self.msg = dict(messageId='m',body=json.dumps(['net','a','1']))

    def test_minimal_stream_payload(self):
        send = Mock()
        relay([record(1),record(2,'person:a'),dict(record(3),eventName='MODIFY')],send)
        send.assert_called_once()
        self.assertEqual(json.loads(send.call_args.args[0]), ['net','a','1'])

    def test_failed_relay(self):
        send = Mock(side_effect=TimeoutError())
        self.assertEqual(relay([record(1)], send)['batchItemFailures'],[{'itemIdentifier':'1'}])

    def test_one_bad_record(self):
        result = consume([self.msg,dict(messageId='bad',body='?')],self.db,lambda text,c:'dns')
        self.assertEqual(result['batchItemFailures'],[{'itemIdentifier':'bad'}])
        self.assertEqual(self.db.get('chat:net:a','1')['topic'],'dns')

    def test_replay(self):
        classify = Mock(return_value='dns')
        consume([self.msg,self.msg],self.db,classify)
        classify.assert_called_once()
        self.assertEqual(self.db.get('stats:net','2025-04-01:a')['dns'],1)

    def test_timeout_remains_pending(self):
        result = consume([self.msg],self.db,Mock(side_effect=TimeoutError()))
        self.assertEqual(result['batchItemFailures'],[{'itemIdentifier':'m'}])
        self.assertNotIn('topic',self.db.get('chat:net:a','1'))

    def test_valid_unknown(self):
        self.assertFalse(consume([self.msg],self.db,lambda q,c:'unknown')['batchItemFailures'])

    def test_invalid_label(self):
        self.assertTrue(consume([self.msg],self.db,lambda q,c:'total')['batchItemFailures'])

    def test_old_messages_skip(self):
        self.assertFalse(consume([dict(messageId='x',body='["net","a","old"]')],
                                 self.db,Mock())['batchItemFailures'])
