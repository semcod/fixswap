"""Bounded Linux local transport for advisory snapshot requests."""
import json
import os
import socket
import struct
import time
import threading
import uuid
import math
from .snapshot_receipt import validate

LIMIT = 8192


def check_request(request, now):
    if not isinstance(request, dict):
        raise ValueError('invalid request')
    rid = request.get('request_id')
    if not isinstance(rid, str) or str(uuid.UUID(rid)) != rid:
        raise ValueError('invalid request id')
    created = request.get('created_at')
    if (request.get('schema') != 'fixswap.uncrash.snapshot-request.v1'
        or request.get('state') != 'requested' or request.get('mode') != 'lightweight'
        or request.get('reason') != 'memory-pressure' or request.get('apply') is not False
        or request.get('snapshot_verified') is not False
        or request.get('expires_in_seconds') != 30
        or type(created) not in (int, float) or not math.isfinite(created)
        or not created <= now <= created + 30):
        raise ValueError('invalid or expired advisory request')
    return rid


class ReplayGuard:
    def __init__(self):
        self.seen = {}
        self.lock = threading.Lock()

    def accept(self, request):
        with self.lock:
            now = time.time()
            rid = check_request(request, now)
            self.seen = {k:v for k,v in self.seen.items() if v >= now}
            if rid in self.seen or len(self.seen) >= 1024:
                raise ValueError('replay or capacity exceeded')
            self.seen[rid] = request['created_at'] + 30


def peer(sock, uid):
    if type(uid) is not int or uid < 0:
        raise ValueError('explicit peer uid required')
    pid, actual, gid = struct.unpack('3i', sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    if actual != uid:
        raise PermissionError('unexpected peer uid')
    return pid


def send(sock, obj):
    data = json.dumps(obj, allow_nan=False, separators=(',', ':')).encode()
    if len(data) > LIMIT:
        raise ValueError('message too large')
    sock.sendall(struct.pack('!I', len(data)) + data)


def receive(sock, deadline):
    def exact(n):
        out = bytearray()
        while len(out) < n:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('message deadline')
            sock.settimeout(remaining)
            chunk = sock.recv(n-len(out))
            if not chunk:
                raise EOFError('truncated frame')
            out.extend(chunk)
        return out
    n = struct.unpack('!I', exact(4))[0]
    if not 0 < n <= LIMIT:
        raise ValueError('invalid frame size')
    obj = json.loads(exact(n))
    if not isinstance(obj, dict):
        raise ValueError('object required')
    return obj


def exchange(path, expected_uid, request):
    check_request(request, time.time())
    if not isinstance(path, str) or not os.path.isabs(path) or '\x00' in path:
        raise ValueError('absolute filesystem socket path required')
    deadline = time.monotonic() + 2
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(2)
        sock.connect(path)
        peer(sock, expected_uid)
        sock.settimeout(max(0.001, deadline-time.monotonic()))
        send(sock, request)
        receipt = receive(sock, deadline)
    result = validate(request, receipt)
    if result['state'] == 'receipt-valid':
        result['authenticated'] = True
    return result


def receive_advisory(sock, expected_uid, guard):
    """Receiver building block; deliberately does not execute snapshots."""
    peer(sock, expected_uid)
    request = receive(sock, time.monotonic()+2)
    guard.accept(request)
    return request
