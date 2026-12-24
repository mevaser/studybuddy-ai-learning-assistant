import unittest
from demo import Sandbox


class DemoTests(unittest.TestCase):
    def test_student_to_teacher(self):
        demo = Sandbox()
        before=demo.call('report', {'course':'net'})
        response=demo.call('ask',{'course':'net','question':'DNS','lang':'he'})
        self.assertEqual(response['sources'][0]['topic'],'dns')
        self.assertEqual(demo.call('report',{'course':'net'})['questions'],before['questions']+1)
        self.assertEqual(demo.call('report',{'course':'cs'})['questions'],0)

    def test_sessions(self):
        first,second=Sandbox(),Sandbox()
        first.call('ask',dict(course='net',question='TCP'))
        self.assertEqual(second.call('history',{'course':'net'}),[])

    def test_no_profile_in_report(self):
        demo=Sandbox()
        demo.call('profile',{'interest':'music'})
        demo.call('ask',{'course':'net','question':'DNS'})
        self.assertNotIn('music',str(demo.call('report',{'course':'net'})))
