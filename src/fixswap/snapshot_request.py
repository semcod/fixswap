"""Versioned advisory handoff; no external commands or snapshot claims."""
import time
import uuid
from .uncrash_bridge import advice


def request(sample, reserve=20):
    plan = advice(sample, reserve)
    if plan['action'] != 'request-lightweight-snapshot':
        return {'state': 'deferred', 'reason': plan['action'], 'apply': False}
    return {'schema': 'fixswap.uncrash.snapshot-request.v1',
            'request_id': str(uuid.uuid4()), 'created_at': time.time(),
            'expires_in_seconds': 30, 'state': 'requested',
            'mode': 'lightweight', 'reason': 'memory-pressure',
            'snapshot_verified': False, 'apply': False}
