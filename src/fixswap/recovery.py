"""Durable write-ahead journal for auto-owned swappiness changes."""
import json, os, tempfile
from pathlib import Path

class Recovery:
    def __init__(self, path, sysctl, boot=None):
        self.path=Path(path); self.sysctl=Path(sysctl)
        self.boot=boot or Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    def syncdir(self):
        fd=os.open(self.path.parent,os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)
    def prepare(self, original, expected, target):
        self.path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(dir=self.path.parent)
        try:
            with os.fdopen(fd,'w') as f:
                json.dump(dict(boot=self.boot,original=original,expected=expected,target=target),f); f.flush(); os.fsync(f.fileno())
            os.replace(tmp,self.path); self.syncdir()
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
    def clear(self):
        self.path.unlink(missing_ok=True); self.syncdir()
    def recover(self, restore):
        if not self.path.exists(): return 'none'
        d=json.loads(self.path.read_text())
        if set(d)!={'boot','original','expected','target'} or any(type(d[k]) is not int or not 0<=d[k]<=200 for k in ('original','expected','target')): raise ValueError('invalid recovery journal')
        if d['boot']!=self.boot:
            self.clear(); return 'old_boot'
        current=int(self.sysctl.read_text())
        if current not in (d['expected'],d['target']):
            return 'conflict'
        if current!=d['original']:
            restore(d['original'],current)
            if int(self.sysctl.read_text())!=d['original']: raise OSError('rollback verification failed')
        self.clear(); return 'restored'
