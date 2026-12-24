import unittest

from backend.access import Actor, Policy, Denied, principal, key
from backend.store import Memory


class Access(unittest.TestCase):
    def setUp(self):
        self.db = Memory()
        self.db.put('class:net', 'member:s', dict(role='student', name='S'))
        self.db.put('class:net', 'member:t', dict(role='teacher', name='T'))
        self.policy = Policy(self.db)
        self.student, self.teacher = Actor('s'), Actor('t', True)

    def test_gateway_claims_only(self):
        with self.assertRaises(Denied):
            principal({'email':'s','groups':['Teachers'],'sub':'s'})

    def test_missing_sub(self):
        with self.assertRaises(Denied):
            principal({'requestContext': {'authorizer':{'jwt':{'claims':{}}}}})

    def test_group_claim(self):
        claims = {'sub':'t', 'cognito:groups':'["Teachers"]', 'token_use':'access'}
        event = {'requestContext':{'authorizer':{'jwt':{'claims':claims}}}}
        self.assertEqual(principal(event), self.teacher)
        claims['token_use'] = 'id'
        with self.assertRaises(Denied):
            principal(event)

    def test_student_can_read_own_course(self):
        self.policy.require(self.student, 'net', 'student')

    def test_cross_course(self):
        with self.assertRaises(Denied):
            self.policy.require(self.student, 'cs', 'student')

    def test_student_cannot_read_dashboard(self):
        with self.assertRaises(Denied):
            self.policy.require(self.student, 'net', 'teacher')

    def test_group_alone_not_enough(self):
        with self.assertRaises(Denied):
            self.policy.require(Actor('s', True), 'net', 'teacher')

    def test_assignment_alone_not_enough(self):
        with self.assertRaises(Denied):
            self.policy.require(Actor('t'), 'net', 'teacher')

    def test_teacher_assignment_scoped(self):
        self.policy.require(self.teacher, 'net', 'teacher')
        with self.assertRaises(Denied):
            self.policy.require(self.teacher, 'cs', 'teacher')

    def test_reserved_delimiters(self):
        for bad in ('', 'a:b', 'a/b', None, 'a'*129):
            with self.assertRaises(ValueError):
                key(bad)

    def test_personal_profile(self):
        self.policy.profile(self.student, {'interest':'music'})
        self.assertEqual(self.policy.profile(self.student), {'interest':'music'})
        self.assertEqual(self.policy.profile(self.teacher), {})

    def test_mass_assignment_rejected(self):
        for field in ('sub','role','email','course','id'):
            with self.assertRaises(ValueError):
                self.policy.profile(self.student, {field:'t'})
