"""Read-only workload attribution; never executes Docker or Ollama commands."""
from pathlib import Path
from collections import defaultdict

def read(p):
    try: return p.read_text().strip()
    except OSError: return None

def classify(name, group):
    n=name.lower()
    if n.startswith('ollama'): return 'ollama'
    if any(x in group for x in ('docker','containerd','kubepods')): return 'container'
    if n.startswith(('chrome','chromium','firefox','brave')): return 'browser'
    return 'other'

def inventory(proc=Path('/proc'), cg=Path('/sys/fs/cgroup')):
    totals=defaultdict(lambda: dict(processes=0,rss_kib=0,swap_kib=0)); skipped=0
    for p in proc.glob('[0-9]*/status'):
        raw=read(p)
        if raw is None: skipped+=1; continue
        d=dict(line.split(':',1) for line in raw.splitlines() if ':' in line)
        try:
            name=d['Name'].strip(); rss=int(d.get('VmRSS','0').split()[0]); swap=int(d.get('VmSwap','0').split()[0])
        except (ValueError,KeyError,IndexError): skipped+=1; continue
        row=totals[classify(name,read(p.parent/'cgroup') or '')]; row['processes']+=1; row['rss_kib']+=rss; row['swap_kib']+=swap
    groups=[]
    rel=read(proc/'self/cgroup') or ''
    for line in rel.splitlines():
        if not line.startswith('0::'): continue
        leaf=(cg / line[3:].lstrip('/')).resolve(); root=cg.resolve()
        if not leaf.is_relative_to(root): continue
        for path in (leaf,*leaf.parents):
            if not path.is_relative_to(root): break
            def num(key):
                x=read(path/key); return int(x) if x and x.isdigit() else None
            current,limit=num('memory.current'),num('memory.max')
            groups.append(dict(path=str(path.relative_to(root)),current=current,limit=limit,swap_current=num('memory.swap.current'),swap_limit=num('memory.swap.max'),near_limit=limit is not None and current is not None and limit>0 and current>=.9*limit))
    notes=[]
    if any(g['near_limit'] for g in groups): notes.append('CGR-001: local cgroup near limit; review workload budget, not host swap')
    if totals.get('ollama',{}).get('swap_kib',0): notes.append('AI-001: Ollama process has swapped pages; inspect active models before unloading')
    if totals.get('container',{}).get('swap_kib',0): notes.append('CTR-001: container processes have swapped pages; inspect container limits')
    return dict(schema='fixswap.workloads/v1',workloads=dict(totals),cgroups=groups,skipped=skipped,notes=notes,scope='visible processes and own cgroup ancestors; RSS may double-count shared pages')
