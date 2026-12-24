"""Class summaries read enrollment and daily counts only, never chat text."""
from collections import Counter
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from .access import Policy, Denied, key


def local_day(stamp):
    ts = datetime.fromisoformat(stamp)
    if ts.tzinfo is None:
        raise ValueError('Expected an offset')
    return ts.astimezone(ZoneInfo('Asia/Jerusalem')).date().isoformat()


def roster(db, actor, course):
    Policy(db).require(actor, course, 'teacher')
    return {sk.split(':')[1]: row['name']
            for sk, row in db.query('class:'+course, 'member:', 'member;')
            if row['role'] == 'student'}


def report(db, actor, course, start, end, student=None):
    Policy(db).require(actor, course, 'teacher')
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    if not 0 <= (last-first).days < 93 or last == date.max:
        raise ValueError('Select 1 to 93 days')
    if student is not None:
        row = db.get('class:'+course, 'member:'+key(student))
        if not row or row['role'] != 'student':
            raise Denied()
        users = [student]
    else:
        users = roster(db, actor, course)
    totals = dict.fromkeys(users, 0)
    days, topics = Counter(), Counter()
    for sk, row in db.query('stats:'+course, first.isoformat(),
                            (last+timedelta(days=1)).isoformat()):
        day, uid = sk.split(':')
        if uid not in totals:
            continue
        count = int(row['total'])
        totals[uid] += count
        days[day] += count
        topics.update({k:int(v) for k,v in row.items() if k != 'total'})
    n, total = len(totals), sum(totals.values())
    active = sum(x > 0 for x in totals.values())
    return dict(questions=total, enrolled=n, active=active, inactive=n-active,
                lowActivity=sum(0 < x < 5 for x in totals.values()),
                perEnrolled=round(total / max(1,n), 2), perActive=round(total / max(1,active), 2),
                days=dict(days), topics=dict(topics), pending=total-sum(topics.values()))
