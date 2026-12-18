"""Read-only hardware discovery and conservative initial policy planning."""
import argparse, json, os, re, uuid
from pathlib import Path
from .governance import event, append
GIB=1024**3

def read(path):
    try: return Path(path).read_text().strip()
    except OSError: return None

def inventory():
    from . import memory
    m=memory(); total=m['total_kib']*1024
    cg=Path('/sys/fs/cgroup'); rel=read('/proc/self/cgroup') or ''
    match=re.search(r'^0::(.*)$',rel,re.M)
    leaf=cg / match[1].lstrip('/') if match else cg
    limits=[]; quotas=[]
    for p in [leaf,*leaf.parents]:
        if p!=cg and cg not in p.parents: continue
        x=read(p/'memory.max'); q=read(p/'cpu.max')
        if x and x.isdigit(): limits.append(int(x))
        if q and len(q.split())==2 and q.split()[0].isdigit(): quotas.append(int(q.split()[0])/int(q.split()[1]))
    cpu=min([len(os.sched_getaffinity(0)),*quotas]); swaps=[]
    for line in (read('/proc/swaps') or '').splitlines()[1:]:
        fields=line.split()
        if len(fields)!=5: continue
        name,kind,size,used,priority=fields
        dev=Path(name).name; rotation=read('/sys/class/block/'+dev+'/queue/rotational')
        medium='zram' if dev.startswith('zram') else 'nvme' if dev.startswith('nvme') else 'hdd' if rotation=='1' else 'ssd' if rotation=='0' else 'unknown'
        swaps.append(dict(name=name,kind=kind,medium=medium,size_kib=int(size),used_kib=int(used),priority=int(priority)))
    container=Path('/.dockerenv').exists() or Path('/run/.containerenv').exists()
    return dict(ram_bytes=total,effective_bytes=min([total,*limits]),available_bytes=m['available_kib']*1024,cpu=cpu,container=container,cgroup_limited=bool(limits and min(limits)<total),cgroup_v2=(cg/'cgroup.controllers').exists(),swaps=swaps,zram_present=Path('/sys/class/zram-control').exists() or Path('/sys/block/zram0').exists(),zswap=read('/sys/module/zswap/parameters/enabled'),psi=Path('/proc/pressure/memory').exists(),swappiness=read('/proc/sys/vm/swappiness'))

def recommend(hw, reserve=20, profile='desktop'):
    if type(reserve) is not int or not 5<=reserve<=80: raise ValueError('reserve must be 5..80')
    if profile not in ('desktop','ai','server','embedded'): raise ValueError('unknown profile')
    ram=hw['effective_bytes']/GIB; cpu=hw['cpu']; media={s['medium'] for s in hw['swaps']}; notes=[]
    low=1; high=60
    if 'hdd' in media or 'unknown' in media: high=20
    elif 'zram' in media and media=={'zram'}: high=100
    elif 'nvme' in media: high=60
    if profile=='ai' and high>60: high=60
    zram=round(min(16,ram*.25),2) if cpu>=2 else 0
    if profile=='embedded': zram=round(min(2,ram*.25),2) if cpu>=2 else 0
    if hw.get('zswap') in ('Y','1'): notes.append('zswap active: compare alternatives, do not stack compression blindly')
    restricted=hw['container'] or hw['cgroup_limited']
    if restricted: notes.append('restricted environment: no host sysctl writes; inspect cgroup limits')
    if not hw['psi']: notes.append('PSI unavailable: monitor only')
    if not media: notes.append('no active swap: provision separately; no automatic creation')
    if 'unknown' in media: notes.append('swapfile or stacked storage: medium unknown; verify backing device')
    policy=dict(schema='fixswap.policy/v1',reserve=reserve,hysteresis=5,low=low,high=high,psi_full_max=5,batch_max_mib=16,allow_swapoff=False,allow_kill=False)
    return dict(schema='fixswap.setup/v1',profile=profile,policy=policy,resources=hw,host_auto_eligible=not restricted and hw['psi'] and bool(media),reserve_gib=round(ram*reserve/100,2),zram_candidate_gib=zram,disk_swap_candidate_gib=round(min(32,max(2,ram*.5)),2),compression_candidate='lz4' if cpu<8 else 'lz4 or zstd (benchmark)',notes=notes,confidence='heuristic; benchmark required',benchmark_candidates=sorted({1,10,20,60,high}))

def main(argv):
    p=argparse.ArgumentParser(); p.add_argument('--reserve',type=int,default=20); p.add_argument('--profile',choices=['desktop','ai','server','embedded'],default='desktop'); p.add_argument('--uri-state',default='.fixswap-uribus'); p.add_argument('--policy-out'); p.add_argument('--event-log'); a=p.parse_args(argv)
    from .bus import Session
    with Session(a.uri_state) as s:
        result=s.call('setup/recommend',{'reserve':a.reserve,'profile':a.profile})['result']
    if a.policy_out:
        with open(a.policy_out,'x') as f: json.dump(result['policy'],f,indent=2)
    if a.event_log: append(a.event_log,event('setup.recommended',result,str(uuid.uuid4())))
    print(json.dumps(result,indent=2))
