"""Bounded, process-local diagnostic cache. Never used for safety decisions."""
from collections import OrderedDict
from copy import deepcopy
from threading import RLock
from time import monotonic

class TelemetryCache:
    def __init__(self, capacity=16, clock=monotonic):
        if capacity < 1: raise ValueError('invalid capacity')
        self.capacity, self.clock = capacity, clock
        self.entries = OrderedDict()
        self.lock = RLock()
        self.hits = self.misses = 0

    def read(self, key, ttl, loader):
        if ttl <= 0: return loader()
        with self.lock:
            now = self.clock()
            entry = self.entries.get(key)
            if entry is not None and 0 <= now-entry[0] < ttl:
                self.hits += 1
                self.entries.move_to_end(key)
                return deepcopy(entry[1])
            self.misses += 1
            self.entries.pop(key, None)
            value = loader()  # failures never become cached successes
            self.entries[key] = (self.clock(), deepcopy(value))
            while len(self.entries) > self.capacity: self.entries.popitem(last=False)
            return value

    def stats(self):
        with self.lock:
            return dict(hits=self.hits, misses=self.misses, entries=len(self.entries))
