"""Durable, conservative campaign reservations. Never refund uncertain attempts."""
import sqlite3
import json
import time
from pathlib import Path

class Budget:
    def __init__(self, path, limit, identity_key):
        self.db = sqlite3.connect(path, timeout=5, isolation_level=None)
        try:
            self.db.execute('PRAGMA synchronous=FULL')
            self.db.execute('CREATE TABLE IF NOT EXISTS campaign (id INTEGER PRIMARY KEY CHECK(id=1), ceiling INTEGER NOT NULL, identity_key TEXT NOT NULL, charged INTEGER NOT NULL)')
            self.db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, ts REAL NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL)')
            self.db.execute('BEGIN IMMEDIATE')
            self.db.execute('INSERT OR IGNORE INTO campaign VALUES (1,?,?,0)', (limit,identity_key))
            if self.db.execute('SELECT ceiling,identity_key FROM campaign').fetchone() != (limit,identity_key):
                raise ValueError('persistent campaign configuration mismatch')
            self.db.commit()
        except BaseException:
            self.db.close(); raise
    def close(self): self.db.close()
    def remaining(self):
        return self.db.execute('SELECT ceiling-charged FROM campaign').fetchone()[0]
    def reserve(self, requested):
        if type(requested) is not int or requested <= 0: raise ValueError('invalid reservation')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            size=min(requested,self.remaining())
            if size:
                self.db.execute('UPDATE campaign SET charged=charged+? WHERE id=1',(size,))
                self.record('reserved', {'mib':size})
            self.db.commit(); return size
        except BaseException:
            self.db.rollback(); raise
    def record(self, kind, payload):
        self.db.execute('INSERT INTO events(ts,kind,payload) VALUES (?,?,?)',(time.time(),kind,json.dumps(payload,allow_nan=False)))
