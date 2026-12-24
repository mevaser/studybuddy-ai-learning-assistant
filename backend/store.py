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
            self.rows[pk, sk] = deepcopy(item)

    def query(self, pk, start, end):
        with self.lock:
            return [(s, deepcopy(item)) for (p, s), item in sorted(self.rows.items())
                    if p == pk and start <= s < end]
