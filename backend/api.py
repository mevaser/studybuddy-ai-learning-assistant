"""Transport-independent application service."""
from datetime import datetime, timezone
import json
import logging
import time

from .access import Denied, Policy, key
from .reports import roster, report, local_day


def fields(data, *allowed):
    if not isinstance(data, dict) or set(data) - set(allowed):
        raise ValueError('Invalid fields')


class Service:
    def __init__(self, db, answer):
        self.db, self.answer, self.policy = db, answer, Policy(db)

    def call(self, actor, route, data):
        if route == 'profile':
            fields(data, 'interest')
            return self.policy.profile(actor, data or None)
        if not isinstance(data, dict):
            raise ValueError
        course = key(data.get('course'))
        if route == 'roster':
            fields(data,'course')
            return roster(self.db, actor, course)
        if route == 'report':
            fields(data,'course','start','end','student')
            if not all(isinstance(data.get(k),str) for k in ('start','end')):
                raise ValueError
            return report(self.db,actor,course,data['start'],data['end'],data.get('student'))
        self.policy.require(actor,course,'student')
        pk = f'chat:{course}:{actor.sub}'
        if route == 'history':
            fields(data,'course')
            rows = (v for _,v in self.db.query(pk,'-','~'))
            return sorted((self.public(row) for row in rows if row['expires'] > time.time()),
                          key=lambda row:row['at'])[-30:]
        if route != 'ask':
            raise ValueError
        fields(data,'course','requestId','question','lang')
        mid = key(data.get('requestId'))
        question, lang = data.get('question'), data.get('lang','en')
        if (not isinstance(question,str) or not question.strip()
                or len(question)>2000 or lang not in ('en','he')):
            raise ValueError
        row = self.db.get(pk,mid)
        if not row:
            preference = self.policy.profile(actor).get('interest','none')
            result = self.answer(course,question,preference,lang)
            at = datetime.now(timezone.utc)
            row = dict(at=at.isoformat(),day=local_day(at.isoformat()),lang=lang,
                       expires=int(at.timestamp())+30*86400, question=question,
                       answer=result['answer'],sources=result['sources'])
            if not self.db.submit(course,actor.sub,mid,row):
                row = self.db.get(pk,mid)
        if row['question'] != question or row['lang'] != lang or row['expires'] <= time.time():
            raise ValueError('Request ID unavailable')
        return self.public(row)

    @staticmethod
    def public(row):
        return {k:row[k] for k in ('question','at','answer','sources')}


def respond(operation):
    try:
        data, status = operation(), 200
    except Denied:
        status, data = 403, {'error':'Not authorized'}
    except (ValueError,UnicodeError):
        status, data = 400, {'error':'Invalid request'}
    except TimeoutError:
        status, data = 503, {'error':'Try again later'}
    except Exception as exc:
        logging.warning('Service failure (%s)',type(exc).__name__)
        status, data = 500, {'error':'Request failed'}
    return {'statusCode':status,'headers':{'Content-Type':'application/json',
            'Cache-Control':'no-store'},'body':json.dumps(data,ensure_ascii=False)}
