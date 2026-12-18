"""Read-only VFS/slab diagnostics; never writes sysctl or drops caches."""
import os
from pathlib import Path


def parse_slab(text, page_size):
    if not text.startswith('slabinfo - version: 2.1'):
        raise ValueError('unsupported slabinfo format')
    rows = []
    for line in text.splitlines()[1:]:
        if not line.strip() or line.startswith('#'):
            continue
        p = line.split()
        try:
            active, total, size, per_slab, pages = map(int, p[1:6])
            i = p.index('slabdata')
            slabs = int(p[i+2])
            if min(active,total,size,per_slab,pages,slabs)<0 or active>total or not pages or not per_slab:
                raise ValueError('invalid counters')
        except (IndexError, ValueError) as e:
            raise ValueError('invalid slabinfo row') from e
        rows.append(dict(name=p[0],active_objects=active,total_objects=total,object_bytes=size,allocated_bytes=slabs*pages*page_size))
    return sorted(rows,key=lambda r:r['allocated_bytes'],reverse=True)


def analyze(limit=20, proc=Path('/proc')):
    if type(limit) is not int or not 1<=limit<=100:
        raise ValueError('limit must be 1..100')
    m={p[0].rstrip(':'):int(p[1]) for line in (proc/'meminfo').read_text().splitlines() if len(p:=line.split())>=2 and p[1].isdigit()}
    result={k:m.get(k) for k in ('MemTotal','MemAvailable','Slab','SReclaimable','SUnreclaim')}
    result['units']='KiB'
    try:
        result['vfs_cache_pressure']=int((proc/'sys/vm/vfs_cache_pressure').read_text())
    except (OSError,ValueError):
        result['vfs_cache_pressure']=None
    try:
        rows=parse_slab((proc/'slabinfo').read_text(),os.sysconf('SC_PAGE_SIZE'))
    except (OSError,ValueError) as e:
        result.update(status='partial',reason=str(e),top=[],vfs_bytes=None)
        return result
    vfs=sum(r['allocated_bytes'] for r in rows if r['name'] in ('ext4_inode_cache','dentry','inode_cache','ovl_inode','shmem_inode_cache'))
    result.update(status='ok',top=rows[:limit],vfs_bytes=vfs,allocated_bytes=sum(r['allocated_bytes'] for r in rows))
    result['advice']='measure VFS cache trend and workload latency; no automatic tuning'
    return result
