"""Read-only workload hints; names are not security identities or authorization."""
from pathlib import Path
from .ranking import rank_processes
from .identity import identity


def classify(name, group=''):
    n=name.lower()
    container=any(x.startswith(('docker-','cri-containerd-','kubepods')) or x in ('docker','containerd') for x in group.split('/'))
    if n.startswith(('gnome-keyring','gpg-agent','ssh-agent','keepass','kwallet')):
        category,priority='credentials','exclude'
    elif n in ('gnome-shell','systemd','dbus-daemon','dbus-broker','ibus-portal') or n.startswith('xdg-desktop-por'):
        category,priority='desktop-critical','exclude'
    elif n in ('cline','opencode','aider','codex'):
        category,priority='coding-agent','high'
    elif n in ('koru','planfile'):
        category,priority='automation-agent','high'
    elif n.startswith(('clickhouse-serv','postgres')):
        category,priority='database','low'
    elif n.startswith('localsearch-ext'):
        category,priority='filesystem-indexer','low'
    elif n.startswith(('qemu-system','qemu-kvm')):
        category,priority='virtual-machine','low'
    elif n.startswith(('ollama','llama-server')):
        category,priority='local-llm','medium'
    elif n.startswith(('firefox','chromium','chrome','brave')) or n=='isolated':
        category,priority='browser','medium'
    elif n in ('java','javaw'):
        category,priority='jvm','medium'
    elif n.startswith(('uvicorn','gunicorn')):
        category,priority='api-server','medium'
    elif n.startswith(('python','node')):
        category,priority='runtime','medium'
    elif n=='nautilus':
        category,priority='file-manager','low'
    else:
        category,priority='unknown','review'
    return dict(category=category, suggested_priority=priority, container_hint=container,
                evidence='comm+cgroup heuristic', authorized=False)


def inventory(limit=20,min_swap_mib=16,root=Path('/proc'),identify=identity):
    rows=[]; skipped=0
    for row in rank_processes(limit,min_swap_mib,root,identify):
        try:
            group=(root/str(row['pid'])/'cgroup').read_text()
            if identify(row['pid'])!=row['identity']:
                skipped+=1; continue
        except (OSError,ValueError,IndexError):
            skipped+=1; continue
        rows.append({**row,**classify(row['name'],group)})
    return dict(schema='fixswap.workload-classification/v1', rows=rows, skipped=skipped,
                scope='top swap candidates; advisory only; no activity measurement')
