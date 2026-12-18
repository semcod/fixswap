"""Bounded JSONL retention for local event logs (Linux)."""
import os, json, fcntl, stat
from pathlib import Path
from contextlib import contextmanager

@contextmanager
def locked(path, exclusive):
    fd=os.open(str(path)+'.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode): raise ValueError('not a regular lock')
        fcntl.flock(fd,fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
        yield
    finally: os.close(fd)

def append_rotating(path, record, max_bytes=8*1024*1024, backups=4):
    if type(max_bytes) is not int or max_bytes<128 or type(backups) is not int or not 1<=backups<=20: raise ValueError('invalid retention')
    path=Path(path); data=(json.dumps(record,separators=(',',':'),allow_nan=False)+'\n').encode()
    if len(data)>max_bytes: raise ValueError('event exceeds segment limit')
    with locked(path,True):
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
        try:
            info=os.fstat(fd)
            if not stat.S_ISREG(info.st_mode): raise ValueError('not a regular log')
            if info.st_size+len(data)>max_bytes:
                os.close(fd); fd=None
                for i in range(backups,0,-1):
                    src=path if i==1 else Path(str(path)+f'.{i-1}')
                    dst=Path(str(path)+f'.{i}')
                    if src.exists(): os.replace(src,dst)
                fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            if os.write(fd,data)!=len(data): raise OSError('partial event write')
        finally:
            if fd is not None: os.close(fd)

def iter_events(path, backups=4):
    path=Path(path)
    with locked(path,False):
        for p in [Path(str(path)+f'.{i}') for i in range(backups,0,-1)]+[path]:
            try: fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            except FileNotFoundError:
                if p==path: raise
                continue
            with os.fdopen(fd) as f:
                if not stat.S_ISREG(os.fstat(f.fileno()).st_mode): raise ValueError('not a regular log')
                for line in f:
                    if line.strip(): yield json.loads(line)
