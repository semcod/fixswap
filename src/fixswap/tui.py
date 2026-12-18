"""Read-only interactive dashboard; explicit dry-run planning via URI Bus."""
import argparse
import curses
import sys
import time
from collections import deque
from . import memory
from .bus import Session


def spark(values):
    glyphs = '▁▂▃▄▅▆▇█'
    return ''.join(glyphs[min(7,max(0,int(v*8/100)))] for v in values)


def pct(value,total):
    return 100*value/max(1,total)


def unwrap(result):
    return result['result']


def screen(win, session, reserve=20, rate=4):
    win.timeout(250)
    history=deque(maxlen=60); swaps=deque(maxlen=60)
    rows=[]; selected=0; last_scan=-float('inf'); last_sample=-float('inf'); initial=None
    message='Read only; R = dry-run plan'; paused=False; backend='pread'
    while True:
        now=time.monotonic()
        if not paused and now-last_sample>=1:
            m=memory(); last_sample=now
            if initial is None: initial=m['swap_used_kib']
            history.append(pct(m['available_kib'],m['total_kib']))
            swaps.append(pct(m['swap_used_kib'],m['swap_total_kib']))
        if not paused and now-last_scan>=15:
            old=rows[selected]['identity'] if rows else None
            try:
                rows=unwrap(session.call('process/rank',{'limit':20,'min_swap_mib':1}))
                selected=next((i for i,r in enumerate(rows) if r['identity']==old),0)
            except Exception as e: message='Ranking unavailable: '+type(e).__name__
            last_scan=now
        win.erase(); h,w=win.getmaxyx()
        def line(y,s,attr=0):
            if 0<=y<h-1 and w>1:
                try: win.addnstr(y,0,s,w-1,attr)
                except curses.error: pass
        line(0,'FIXSWAP 0.9.30 | READ ONLY '+('PAUSED' if paused else '|/-\\'[int(now*4)%4]),curses.A_BOLD)
        line(1,f"RAM available {m['available_kib']/1048576:.2f} GiB  {history[-1]:.1f}%  reserve {reserve}%")
        line(2,'RAM  '+spark(history)); line(3,f"SWAP used {m['swap_used_kib']/1048576:.2f} GiB  net decrease {(initial-m['swap_used_kib'])/1024:+.1f} MiB")
        line(4,'SWAP '+spark(swaps)); line(5,f'Plan: {backend} | {rate} MiB/s | 4 MiB | no writes')
        line(6,'PID       SWAP MiB    RSS MiB     NAME',curses.A_BOLD)
        count=max(0,h-11); start=max(0,selected-count+1)
        for i,r in enumerate(rows[start:start+count],start):
            name=''.join(c if c.isprintable() else '?' for c in r['name'])
            line(7+i-start,f"{r['pid']:<9} {r['swap_kib']/1024:9.1f} {r['rss_kib']/1024:10.1f}   {name}",curses.A_REVERSE if i==selected else 0)
        line(h-4,message); line(h-3,'Up/Down select | R plan | B backend | +/- rate')
        line(h-2,'P pause display | Q quit | global delta is not recovery proof')
        win.refresh(); key=win.getch()
        if key in (ord('q'),ord('Q')): return
        if key in (ord('p'),ord('P')): paused=not paused
        if key==curses.KEY_UP: selected=max(0,selected-1)
        if key==curses.KEY_DOWN: selected=min(max(0,len(rows)-1),selected+1)
        if key==ord('+'): rate=min(16,rate+1)
        if key==ord('-'): rate=max(1,rate-1)
        if key in (ord('b'),ord('B')): backend='process-vm-readv' if backend=='pread' else 'pread'
        if key in (ord('r'),ord('R')) and rows:
            r=rows[selected]
            try:
                result=unwrap(session.call('pages/recover',dict(pid=r['pid'],expected_identity=r['identity'],reserve=reserve,rate_mib=rate,limit_mib=4,backend=backend)))
                message=f"DRY RUN PID {r['pid']}: {result['selected_pages']} selected; no migration"
            except Exception as e: message='Plan failed: '+type(e).__name__


def main(argv):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--reserve',type=int,default=20,choices=range(20,81)); p.add_argument('--rate-mib',type=int,default=4,choices=range(1,17)); p.add_argument('--state',default='.fixswap-uribus'); a=p.parse_args(argv)
    if not sys.stdin.isatty() or not sys.stdout.isatty(): p.error('interactive terminal required')
    try:
        with Session(a.state,apply=False) as session: curses.wrapper(screen,session,a.reserve,a.rate_mib)
    except (ImportError,OSError,curses.error) as e: p.exit(1,f'TUI unavailable: {e}\n')
