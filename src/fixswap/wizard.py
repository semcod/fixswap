"""Interactive recovery selection; explicit confirmation, no implicit writes."""
import argparse
import json
import sys
from . import memory
from .bus import Session
from .multi_recovery import multi
from .terminal import Dashboard
from .profiler import detail


def select(rows, text):
    if not text.strip():
        return []
    indices = [int(x) for x in text.split()]
    if len(set(indices)) != len(indices) or any(i < 1 or i > len(rows) for i in indices):
        raise ValueError('invalid or duplicate selection')
    return [rows[i-1]['identity'].copy() for i in indices]


def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--apply', action='store_true')
    p.add_argument('--state', default='.fixswap-uribus')
    p.add_argument('--total-mib', type=int, default=64)
    p.add_argument('--reserve', type=int, default=20)
    p.add_argument('--rate-mib', type=int, default=4)
    p.add_argument('--backend', choices=['pread','process-vm-readv','auto'], default='process-vm-readv')
    p.add_argument("--benchmark-report")
    a = p.parse_args(argv)
    from .backend_selection import resolve
    try: a.backend = resolve(a.backend, a.benchmark_report)
    except (OSError, ValueError) as e: p.error(str(e))
    if not (1 <= a.total_mib <= 32768 and 20 <= a.reserve <= 80 and 1 <= a.rate_mib <= 16):
        p.error('invalid recovery settings')
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        p.error('interactive terminal required; use recover-multi for scripts')
    def say(s): print(s, file=sys.stderr, flush=True)
    def ask(s):
        say(s)
        return input()
    ui = Dashboard(a.reserve)
    try:
        with Session(a.state, apply=False) as s:
            rows = s.call('process/rank', {'limit':100,'min_swap_mib':1})
            if isinstance(rows, dict): rows = rows['result']
        if not rows:
            say('No candidates'); return
        m = memory()
        say(f"RAM available {m['available_kib']/1048576:.2f} GiB | SWAP used {m['swap_used_kib']/1048576:.2f} GiB")
        for i,r in enumerate(rows,1):
            name = ''.join(c if c.isprintable() else '?' for c in r['name'])
            say(f"{i:3} PID {r['pid']:7} {name:24.24} SWAP {r['swap_kib']/1024:9.1f} MiB")
        ids = select(rows, ask('Select row numbers separated by spaces (empty cancels):'))
        if not ids: return
        say(f"Selected PIDs: {', '.join(str(i['pid']) for i in ids)} | budget {a.total_mib} MiB | reserve {a.reserve}% + 5 pp | {a.backend}")
        if a.apply and ask('Experimental memory read. Type APPLY to authorize selected identities:') != 'APPLY':
            say('Cancelled'); return
        with Session(a.state, apply=a.apply) as s:
            ui.draw(memory(), 'START', 'Authorized selection' if a.apply else 'Dry run')
            result = multi(s.call, ids, total_mib=a.total_mib, reserve=a.reserve, rate_mib=a.rate_mib, max_rate_mib=a.rate_mib, backend=a.backend, apply=a.apply, until_reserve=True, progress=lambda r: ui.draw(memory(),'RECOVERY',f"PID {r['pid']} | observed {r['session_observed_bytes']/1048576:.2f} MiB | {detail(r.get('profile'))}"))
        print(json.dumps(result, indent=2))
    except (KeyboardInterrupt, EOFError): p.exit(130,'Cancelled\n')
    except (ValueError, OSError, RuntimeError, ImportError, KeyError) as e: p.exit(1,f'Stopped: {e}\n')
    finally: ui.finish()
