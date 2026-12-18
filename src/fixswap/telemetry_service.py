"""Opt-in same-user diagnostic socket; never a source for recovery guards."""
import argparse
import json
import os
import socket
import socketserver
import stat
import struct
import time
from pathlib import Path
from .dashboard import read, TTL
from .telemetry import TelemetryCache

MAX_REPLY = 1024 * 1024
VIEWS = frozenset(k for k,v in TTL.items() if v > 0)

def default_path():
    return Path(os.environ.get('XDG_RUNTIME_DIR', f'/tmp/fixswap-{os.getuid()}')) / 'fixswap-telemetry' / 'diagnostics.sock'

def private_directory(path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    s = path.parent.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid != os.getuid() or s.st_mode & 0o077:
        raise PermissionError('socket directory must be private and owned by current UID')

class Server(socketserver.UnixStreamServer):
    def __init__(self, path, call):
        self.path = Path(path)
        private_directory(self.path)
        self.cache = TelemetryCache()
        self.call = call
        self.started = time.monotonic()
        super().__init__(str(path), Handler)
        os.chmod(path, 0o600)
        self.inode = self.path.lstat().st_ino
    def server_close(self):
        super().server_close()
        if hasattr(self, 'inode'):
            try:
                if self.path.lstat().st_ino == self.inode: self.path.unlink()
            except FileNotFoundError: pass
    def query(self, view):
        if view == 'stats':
            return dict(cache=self.cache.stats(), uptime_s=time.monotonic()-self.started,
                        cpu_s=time.process_time())
        if view not in VIEWS: raise ValueError('unsupported view')
        return read(self.call, view, cache=self.cache)

class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(3)
        try:
            _,uid,_ = struct.unpack('3i',self.request.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            if uid != os.getuid(): return
            raw = self.rfile.readline(257)
            if len(raw)>256 or not raw.endswith(b'\n'): raise ValueError('invalid request')
            req = json.loads(raw)
            if not isinstance(req,dict) or set(req)!= {'view'} or not isinstance(req['view'],str): raise ValueError('invalid request')
            data = json.dumps({'ok':True,'result':self.server.query(req['view'])},allow_nan=False).encode()
            if len(data)>MAX_REPLY: raise ValueError('response too large')
        except Exception:
            data = b'{"ok":false,"error":"diagnostic unavailable"}'
        try: self.wfile.write(data+b'\n')
        except OSError: pass

def query(view, path=None):
    path = Path(path or default_path())
    private_directory(path)
    s = path.lstat()
    if not stat.S_ISSOCK(s.st_mode) or s.st_uid != os.getuid() or s.st_mode & 0o077: raise PermissionError('untrusted socket')
    with socket.socket(socket.AF_UNIX) as conn:
        conn.settimeout(15)
        conn.connect(str(path))
        _,uid,_ = struct.unpack('3i',conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
        if uid != os.getuid(): raise PermissionError('untrusted peer')
        conn.sendall(json.dumps({'view':view}).encode()+b'\n')
        with conn.makefile('rb') as f: raw=f.readline(MAX_REPLY+2)
    if len(raw)>MAX_REPLY+1 or not raw.endswith(b'\n'): raise ValueError('invalid reply')
    response=json.loads(raw)
    if response.get('ok') is not True: raise RuntimeError('remote diagnostic failed')
    return response['result']

def main(argv):
    p=argparse.ArgumentParser(); p.add_argument('action',choices=['listen','kernel','slab','workloads','stats']); p.add_argument('--socket',type=Path,default=default_path()); p.add_argument('--state',default='.fixswap-telemetry-uribus'); a=p.parse_args(argv)
    if a.action!='listen': print(json.dumps(query(a.action,a.socket),indent=2)); return
    from .bus import Session
    def call(name,args):
        with Session(a.state) as session: return session.call(name,args)
    with Server(a.socket,call) as server:
        try: server.serve_forever()
        except KeyboardInterrupt: pass
