"""In-memory implementation used by the local demo and unit tests."""
from copy import deepcopy
from threading import RLock


class Memory:
    def __init__(self):
        self.rows = {}
        self.lock = RLock()

    def get(self, pk, sk):
        with self.lock:
            return deepcopy(self.rows.get((pk, sk)))

    def put(self, pk, sk, item):
        with self.lock:
            self.rows.setdefault((pk, sk), {}).update(deepcopy(item))

    def query(self, pk, start, end):
        with self.lock:
            return [(s, deepcopy(item)) for (p, s), item in sorted(self.rows.items())
                    if p == pk and start <= s < end]

    def increment(self, course, uid, day, field):
        stats = self.rows.setdefault(('stats:'+course, day+':'+uid), {})
        stats[field] = stats.get(field,0) + 1

    def submit(self, course, uid, mid, msg):
        with self.lock:
            pk = f'chat:{course}:{uid}'
            if (pk,mid) in self.rows:
                return False
            self.put(pk,mid,msg)
            self.increment(course,uid,msg['day'],'total')
            return True

    def classified(self, course, uid, mid, topic):
        with self.lock:
            row = self.rows[f'chat:{course}:{uid}',mid]
            if 'topic' in row:
                return False
            row['topic'] = topic
            self.increment(course,uid,row['day'],topic)
            return True
