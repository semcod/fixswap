"""Local privileged broker. Only fixed lifecycle operations are exposed."""
import argparse, json, os, socket, socketserver, struct, subprocess, sys
from pathlib import Path

SOCKET='/run/fixswap/control.sock'
PREFIX='proc://fixswap/service/'

class Worker:
    def __init__(self, state, spawn=subprocess.Popen):
        self.state=Path(state); self.spawn=spawn; self.child=None
    def status(self):
        return {'running': self.child is not None and self.child.poll() is None, 'exit_code': self.child.poll() if self.child else None}
    def dispatch(self, request):
        if not isinstance(request,dict) or set(request)!={'uri','args'}: raise ValueError('invalid envelope')
        uri,args=request['uri'],request['args']
        if not isinstance(args,dict): raise ValueError('invalid arguments')
        if uri==PREFIX+'status' and not args: return self.status()
        if uri==PREFIX+'stop' and not args:
            if self.status()['running']:
                self.child.terminate(); self.child.wait(timeout=15)
            return self.status()
        if uri!=PREFIX+'start' or set(args)!={'reserve','profile'}: raise ValueError('unsupported operation')
        reserve,profile=args['reserve'],args['profile']
        if type(reserve) is not int or not 5<=reserve<=80 or profile not in ('ai','desktop','server','embedded'): raise ValueError('invalid policy')
        if self.status()['running']: raise ValueError('already running')
        self.child=self.spawn([sys.executable,'-m','fixswap.worker','auto-child','--hardware','--profile',profile,'--reserve',str(reserve),'--apply','--uri-state',str(self.state/'uri'),'--event-log',str(self.state/'events.jsonl')],cwd=self.state,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},stdin=subprocess.DEVNULL)
        return self.status()

class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(3)
        try:
            pid,uid,gid=struct.unpack('3i',self.request.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            raw=self.rfile.readline(4097)
            if len(raw)>4096 or not raw.endswith(b'\n'): raise ValueError('invalid frame')
            result=self.server.worker.dispatch(json.loads(raw))
            response={'result':result}
            print(json.dumps({'type':'service.request','uid':uid,'pid':pid,'uri':json.loads(raw)['uri'],'result':result}),flush=True)
        except Exception as e:
            response={'error':type(e).__name__}; print(json.dumps({'type':'service.error','error':type(e).__name__}),flush=True)
        self.wfile.write(json.dumps(response).encode()+b'\n')

def request(action,args=None,path=SOCKET):
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(20); s.connect(path)
        s.sendall(json.dumps({'uri':PREFIX+action,'args':args or {}}).encode()+b'\n')
        with s.makefile('rb') as f: result=json.loads(f.readline(65537))
    if 'error' in result: raise RuntimeError(result['error'])
    return result['result']

def main(argv):
    if argv and argv[0]=='auto-child':
        from .auto import main as auto
        return auto(argv[1:])
    p=argparse.ArgumentParser(); p.add_argument('action',choices=['listen','status','start','stop']); p.add_argument('--reserve',type=int,default=20); p.add_argument('--profile',default='ai'); a=p.parse_args(argv)
    if a.action!='listen':
        print(json.dumps(request(a.action,{'reserve':a.reserve,'profile':a.profile} if a.action=='start' else {}))); return
    if os.geteuid()!=0 or os.environ.get('LISTEN_PID')!=str(os.getpid()) or os.environ.get('LISTEN_FDS')!='1': p.error('requires root and systemd socket activation')
    server=socketserver.UnixStreamServer(SOCKET,Handler,bind_and_activate=False)
    server.socket.close(); server.socket=socket.socket(fileno=3); server.worker=Worker('/var/lib/fixswap')
    import signal
    def stop(*_): raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        server.worker.dispatch({'uri':PREFIX+'stop','args':{}}); server.server_close()

if __name__=='__main__': main(sys.argv[1:])
