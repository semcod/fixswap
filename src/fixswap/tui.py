"""Read-only interactive dashboard; explicit dry-run planning via URI Bus."""
import argparse
import json
from .dashboard import read as read_dashboard
import copy
import curses
import sys
import time
from threading import Event
from concurrent.futures import ThreadPoolExecutor
from collections import deque
from . import memory
from .bus import Session
from .profiler import detail


def spark(values):
    glyphs = '▁▂▃▄▅▆▇█'
    return ''.join(glyphs[min(7,max(0,int(v*8/100)))] for v in values)


def pct(value,total):
    return 100*value/max(1,total)


def unwrap(result):
    return result['result']


class Jobs:
    """One outstanding bus operation; no concurrent access to Session."""
    def __init__(self):
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.future = None
        self.kind = None
        self.cancel = Event()
    def submit(self, kind, fn, *args):
        if self.future is not None:
            return False
        self.cancel.clear()
        self.kind = kind
        self.future = self.pool.submit(fn, *args)
        return True
    def poll(self):
        if self.future is None or not self.future.done():
            return None
        f, kind = self.future, self.kind
        self.future = None
        try:
            return kind, f.result(), None
        except Exception as e:
            return kind, None, type(e).__name__
    def close(self):
        self.cancel.set()
        self.pool.shutdown(wait=True, cancel_futures=True)


def protection_line(status):
    if status is None:
        return 'UNCRASH: status unavailable / snapshot unverified'
    service = status.get('service', 'unknown')
    if service not in {'active','inactive','failed','activating','deactivating'}:
        service = 'unknown'
    cli = 'found' if status.get('cli_on_path') is True else 'not found in PATH'
    return f'UNCRASH: CLI {cli} | service {service} | snapshot unverified'


def execute_plan(path, plan):
    with Session(path, apply=True) as session:
        return session.call("pages/recover", copy.deepcopy(plan))

def execute_campaign(path, plan, total_mib, cancelled=lambda: False):
    from .multi_recovery import multi
    with Session(path, apply=True) as session:
        return multi(session.call, [copy.deepcopy(plan['expected_identity'])],
                     total_mib=total_mib, reserve=plan['reserve'], batch_mib=4,
                     rate_mib=plan['rate_mib'], max_rate_mib=plan['rate_mib'],
                     backend=plan['backend'], apply=True, until_reserve=True, cancelled=cancelled)


def screen(win, session, reserve=20, rate=4, apply_path=None, campaign_mib=16):
    jobs = Jobs()
    try:
        return _screen(win, session, reserve, rate, jobs, apply_path, campaign_mib)
    finally:
        jobs.close()


def _screen(win, session, reserve, rate, jobs, apply_path=None, campaign_mib=16):
    win.timeout(250)
    history=deque(maxlen=60); swaps=deque(maxlen=60)
    rows=[]; selected=0; last_scan=-float('inf'); last_sample=-float('inf'); initial=None
    message='Read only; R = dry-run plan'; paused=False; backend='pread'
    pending=None; approved=None
    from .telemetry import TelemetryCache
    telemetry=TelemetryCache()
    diagnostic=None; diagnostic_offset=0
    protection=None; last_protection=-float("inf")
    while True:
        now=time.monotonic()
        if not paused and now-last_sample>=1:
            m=memory(); last_sample=now
            if initial is None: initial=m['swap_used_kib']
            history.append(pct(m['available_kib'],m['total_kib']))
            swaps.append(pct(m['swap_used_kib'],m['swap_total_kib']))
        done=jobs.poll()
        if done:
            kind, result, error=done
            if kind=='Diagnostic':
                diagnostic=json.dumps(result,indent=2).splitlines() if not error else [error]
                diagnostic_offset=0
            elif kind=='Protection':
                protection=None if error else unwrap(result)
            elif error: message=kind+' failed: '+error; approved=None; pending=None
            elif kind=='Ranking':
                old=rows[selected]['identity'] if rows else None
                rows=unwrap(result)
                selected=next((i for i,r in enumerate(rows) if r['identity']==old),0)
            elif kind=='Campaign':
                message=f"Observed {result['observed_bytes']/1048576:.2f} MiB; attempted {result['attempted_mib']} MiB; {result['stop']} | {detail(result.get('profile'))}"
            elif kind=='Apply':
                result=unwrap(result)
                message=f"Observed RAM {result['observed_present_bytes']/1048576:.2f} MiB; VmSwap delta {(result['vm_swap_before_kib']-result['vm_swap_after_kib'])/1024:+.2f} MiB; {result['stop']}"
            else:
                result=unwrap(result)
                approved=pending if result['selected_pages']>0 else None
                pending=None
                message=f"DRY RUN PID {result['pid']}: {result['selected_pages']} selected; no migration"
        if not paused and now-last_scan>=15:
            if jobs.submit('Ranking',session.call,'process/rank',{'limit':20,'min_swap_mib':1}):
                last_scan=now
        if not paused and now-last_protection>=30:
            if jobs.submit('Protection',session.call,'protection/status',{}):
                last_protection=now
        win.erase(); h,w=win.getmaxyx()
        def line(y,s,attr=0):
            if 0<=y<h-1 and w>1:
                try: win.addnstr(y,0,s,w-1,attr)
                except curses.error: pass
        line(0,('FIXSWAP 0.9.68 | '+('EXPERIMENTAL APPLY ENABLED ' if apply_path else 'READ ONLY '))+('PAUSED' if paused else '|/-\\'[int(now*4)%4]),curses.A_BOLD)
        line(1,f"RAM available {m['available_kib']/1048576:.2f} GiB  {history[-1]:.1f}%  reserve {reserve}%")
        line(2,'RAM  '+spark(history)); line(3,f"SWAP used {m['swap_used_kib']/1048576:.2f} GiB  net decrease {(initial-m['swap_used_kib'])/1024:+.1f} MiB")
        line(4,'SWAP '+spark(swaps)); line(5,f'Plan: {backend} | {rate} MiB/s | 4 MiB | no writes')
        line(6,protection_line(protection))
        line(7,'PID       SWAP MiB    RSS MiB     NAME',curses.A_BOLD)
        count=max(0,h-12); start=max(0,selected-count+1)
        for i,r in enumerate(rows[start:start+count],start):
            name=''.join(c if c.isprintable() else '?' for c in r['name'])
            line(8+i-start,f"{r['pid']:<9} {r['swap_kib']/1024:9.1f} {r['rss_kib']/1024:10.1f}   {name}",curses.A_REVERSE if i==selected else 0)
        line(h-4,(jobs.kind+(" stopping after batch..." if jobs.cancel.is_set() else " running...") if jobs.future is not None else message)); line(h-3,'Up/Down select | R plan | B backend | +/- rate')
        line(h-2,f'A apply 4 MiB | C campaign {campaign_mib} MiB | X stop campaign | P display | Q quit')
        if diagnostic is not None:
            win.erase(); line(0,'FIXSWAP diagnostics | Esc back | Up/Down scroll',curses.A_BOLD)
            for i,text in enumerate(diagnostic[diagnostic_offset:diagnostic_offset+max(0,h-2)]): line(i+1,text)
        else:
            line(h-3,'F2 kernel F3 slab F4 workloads F5 sessions F6 cgroup | R plan')
        win.refresh(); key=win.getch()
        if diagnostic is not None:
            if key==27: diagnostic=None
            elif key==curses.KEY_UP: diagnostic_offset=max(0,diagnostic_offset-1)
            elif key==curses.KEY_DOWN: diagnostic_offset=min(max(0,len(diagnostic)-1),diagnostic_offset+1)
            elif key in (ord('q'),ord('Q')): return
            continue
        views={curses.KEY_F2:'kernel',curses.KEY_F3:'slab',curses.KEY_F4:'workloads',curses.KEY_F5:'sessions',curses.KEY_F6:'cgroup'}
        if key in views:
            view=views[key]
            if view=='cgroup' and not rows: message='Select a process first'
            elif not jobs.submit('Diagnostic',read_dashboard,session.call,view,rows[selected]['pid'] if view=='cgroup' else None,telemetry): message='Busy; retry'
            continue
        if key in (ord('q'),ord('Q')): return
        if key in (ord('x'),ord('X')) and jobs.kind=='Campaign' and jobs.future is not None:
            jobs.cancel.set()
        if key in (ord('p'),ord('P')): paused=not paused
        if key==curses.KEY_UP: selected=max(0,selected-1)
        if key==curses.KEY_DOWN: selected=min(max(0,len(rows)-1),selected+1)
        if key==ord('+'): rate=min(16,rate+1)
        if key==ord('-'): rate=max(1,rate-1)
        if key in (ord('b'),ord('B')): backend='process-vm-readv' if backend=='pread' else 'pread'
        if key in (ord('r'),ord('R')) and rows:
            r=rows[selected]
            plan=dict(pid=r['pid'],expected_identity=r['identity'],reserve=reserve,rate_mib=rate,limit_mib=4,backend=backend)
            if jobs.submit('Plan',session.call,'pages/recover',plan):
                pending=copy.deepcopy(plan); approved=None
            else: message='Busy; retry after current operation'
        if key in (ord('a'),ord('A'),ord('c'),ord('C')):
            if not apply_path or not approved or not rows or rows[selected]['identity']!=approved['expected_identity'] or rate!=approved['rate_mib'] or backend!=approved['backend']:
                message='Apply unavailable: enable explicitly and prepare matching plan'
            elif (jobs.submit('Campaign',execute_campaign,apply_path,approved,campaign_mib,jobs.cancel.is_set) if key in (ord('c'),ord('C')) else jobs.submit('Apply',execute_plan,apply_path,approved)):
                approved=None
            else: message='Busy; retry after current operation'



def main(argv):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--reserve',type=int,default=20,choices=range(20,81)); p.add_argument('--rate-mib',type=int,default=4,choices=range(1,17)); p.add_argument('--state',default='.fixswap-uribus'); p.add_argument('--enable-apply',action='store_true'); p.add_argument('--campaign-mib',type=int,default=16,choices=range(4,257)); a=p.parse_args(argv)
    if not sys.stdin.isatty() or not sys.stdout.isatty(): p.error('interactive terminal required')
    try:
        with Session(a.state,apply=False) as session: curses.wrapper(screen,session,a.reserve,a.rate_mib,a.state if a.enable_apply else None,a.campaign_mib)
    except (ImportError,OSError,curses.error) as e: p.exit(1,f'TUI unavailable: {e}\n')
