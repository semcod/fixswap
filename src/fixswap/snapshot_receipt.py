"""Validate an advisory receipt, without claiming authenticated snapshot integrity."""
import math
import re
import time
import uuid


def validate(request, receipt, *, now=None):
    def reject(reason):
        return {'state': 'rejected', 'reason': reason, 'snapshot_verified': False}
    if not isinstance(request, dict) or not isinstance(receipt, dict):
        return reject('invalid-object')
    if request.get('schema') != 'fixswap.uncrash.snapshot-request.v1' or request.get('state') != 'requested':
        return reject('invalid-request')
    if receipt.get('schema') != 'fixswap.uncrash.snapshot-receipt.v1':
        return reject('invalid-schema')
    rid = request.get('request_id')
    try:
        if str(uuid.UUID(rid)) != rid or receipt.get('request_id') != rid:
            return reject('request-mismatch')
    except (ValueError, TypeError, AttributeError):
        return reject('invalid-id')
    created = request.get('created_at')
    completed = receipt.get('completed_at')
    now = time.time() if now is None else now
    if not all(type(x) in (int, float) and math.isfinite(x) for x in (created, completed, now)):
        return reject('invalid-time')
    if request.get('expires_in_seconds') != 30 or not created <= completed <= now <= created + 30:
        return reject('expired-or-invalid-time')
    if receipt.get('state') != 'completed':
        return reject('not-completed')
    digest = receipt.get('manifest_sha256')
    if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
        return reject('invalid-digest')
    return {'state': 'receipt-valid', 'request_id': rid, 'manifest_sha256': digest,
            'authenticated': False, 'snapshot_verified': False}
