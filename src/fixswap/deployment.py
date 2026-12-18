"""Versioned policy registry; activation is explicit and never writes sysctl."""
import argparse, hashlib, json, os, tempfile, fcntl
from pathlib import Path
from .governance import load_policy

def canonical(policy):
    return json.dumps(policy, sort_keys=True, separators=(',', ':')).encode()

def validate(policy):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'policy.json'; p.write_bytes(canonical(policy)); return load_policy(p)

def digest(policy):
    return hashlib.sha256(canonical(policy)).hexdigest()

def atomic(path, data):
    fd,name=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(name,path)
        fd=os.open(path.parent,os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)
    finally:
        if os.path.exists(name): os.unlink(name)

def registry(directory, action, policy=None, version=None, expected=None):
    root=Path(directory); root.mkdir(mode=0o700,parents=True,exist_ok=True)
    if root.is_symlink() or root.stat().st_uid!=os.geteuid() or root.stat().st_mode & 0o022:
        raise PermissionError('registry must be owned by caller and not group/world writable')
    with (root/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        statepath=root/'state.json'
        state=json.loads(statepath.read_text()) if statepath.exists() else {'active':None,'previous':None,'versions':{}}
        for key,p in state['versions'].items():
            if digest(validate(p))!=key: raise ValueError('registry integrity failure')
        if action=='status': return state
        if action=='stage':
            p=validate(policy); version=digest(p); state['versions'][version]=p
        elif action in ('activate','rollback'):
            if expected!=state['active']: raise ValueError('active version conflict')
            if action=='rollback': version=state['previous']
            if version not in state['versions']: raise ValueError('unknown version')
            if version!=state['active']: state['previous'],state['active']=state['active'],version
        else: raise ValueError('unknown action')
        atomic(statepath,canonical(state))
        return {'version':version,'active':state['active'],'previous':state['previous'],'kernel_changed':False}

def main(argv):
    p=argparse.ArgumentParser(); p.add_argument('action',choices=['stage','status','activate','rollback','export']); p.add_argument('--registry',default='.fixswap-policies'); p.add_argument('--policy'); p.add_argument('--version'); p.add_argument('--expected'); p.add_argument('--out'); p.add_argument('--uri-state',default='.fixswap-uribus'); a=p.parse_args(argv)
    from .bus import Session
    args={'directory':a.registry,'action': 'status' if a.action=='export' else a.action}
    if a.action=='stage': args['policy']=load_policy(a.policy)
    if a.action in ('activate','rollback'): args.update(version=a.version,expected=a.expected)
    with Session(a.uri_state) as s: result=s.call('policy/registry',args)['result']
    if a.action=='export':
        if not result['active'] or not a.out: p.error('active policy and --out required')
        with open(a.out,'x') as f: json.dump(result['versions'][result['active']],f,indent=2)
    else: print(json.dumps(result,indent=2))
