import unittest
from backend.access import Actor, Denied
from backend.store import Memory
from backend.reports import report, local_day

teacher = Actor('t', True)


def classroom(db):
    for uid in ('a', 'b', 'c', 't'):
        db.put('class:net', 'member:'+uid, dict(name=uid, role='teacher' if uid=='t' else 'student'))
    return db


class Reports(unittest.TestCase):
    def setUp(self):
        self.db = classroom(Memory())
        for day, user, total in [('01','a',4), ('02','b',5), ('03','b',1)]:
            self.db.put('stats:net','2025-04-'+day+':'+user, {'total':total, 'dns':1})
        self.db.put('stats:cs','2025-04-02:a',{'total':200})
        self.db.put('person:a','profile',{'interest':'sensitive'})

    def read(self, start='2025-04-01', end='2025-04-02', student=None):
        return report(self.db, teacher, 'net', start, end, student)

    def test_single_day(self):
        self.assertEqual(self.read('2025-04-02')['questions'],5)

    def test_end_day_and_course_boundary(self):
        self.assertEqual(self.read()['questions'],9)

    def test_averages(self):
        r = self.read()
        self.assertEqual((r['perEnrolled'],r['perActive']), (3,4.5))

    def test_zero_vs_low(self):
        r = self.read()
        self.assertEqual((r['inactive'],r['lowActivity']), (1,1))

    def test_no_activity(self):
        r = self.read('2025-02-01','2025-02-02')
        self.assertEqual((r['inactive'], r['perActive']), (3,0))

    def test_empty_class(self):
        self.db.put('class:cs','member:t',{'role':'teacher'})
        self.assertEqual(report(self.db,teacher,'cs','2025-04-01','2025-04-01')['perEnrolled'],0)

    def test_no_personal_fields(self):
        self.assertNotIn('sensitive',str(self.read()))
        self.assertNotIn('roster', self.read())
        self.assertNotIn('name', self.read(student='a'))

    def test_personal_view(self):
        self.assertEqual(self.read(student='a')['questions'],4)
        self.assertEqual(self.read(student='c')['questions'],0)

    def test_unknown_student(self):
        with self.assertRaises(Denied):
            self.read(student='outsider')

    def test_unauthorized(self):
        with self.assertRaises(Denied):
            report(self.db, Actor('a'), 'net', '2025-04-01', '2025-04-02')

    def test_range_validation(self):
        for start in ['bad','2025-05-01','2020-04-01']:
            with self.assertRaises(ValueError):
                self.read(start)

    def test_timezone_and_dst(self):
        self.assertEqual(local_day('2025-04-02T20:59:59Z'),'2025-04-02')
        self.assertEqual(local_day('2025-04-02T21:00:00Z'),'2025-04-03')
        self.assertEqual(local_day('2025-01-02T21:00:00Z'),'2025-01-02')
        with self.assertRaises(ValueError):
            local_day('2025-04-02T12:00:00')
