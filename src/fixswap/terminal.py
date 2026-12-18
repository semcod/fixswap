"""TTY-only measured dashboard; stdout remains machine-readable JSON."""
import sys
import time
import threading
from . import memory


def bar(percent, width=24):
    n = round(max(0, min(100, percent))*width/100)
    return '#' * n + '-' * (width-n)


class Dashboard:
    def __init__(self, reserve=20, stream=None, enabled=True):
        self.stream = stream if stream is not None else sys.stderr
        self.enabled = enabled and self.stream.isatty()
        self.reserve = reserve
        self.initial = None
        self.lines = 0
        self.tick = 0

    def draw(self, m, phase, detail=''):
        if not self.enabled: return
        if self.initial is None: self.initial = dict(m)
        total = max(1,m['total_kib']); available=m['available_kib']
        used=m['swap_used_kib']; delta=self.initial['swap_used_kib']-used
        pct=100*available/total
        swap_total=m.get('swap_total_kib',0)
        swapbar=bar(100*used/swap_total) if swap_total else '-'*24
        spinner = "|/-" + chr(92)
        rows=[f"Fixswap {spinner[self.tick%4]}  {phase}",
              f"RAM available [{bar(pct)}] {available/1048576:.2f}/{total/1048576:.2f} GiB ({pct:.1f}%)",
              f"SWAP used     [{swapbar}] {used/1048576:.2f} GiB",
              f"RAM reserve {self.reserve}% | SWAP net decrease {delta/1024:+.1f} MiB",
              detail[:100]]
        self.tick+=1
        self.stream.write((f'\x1b[{self.lines}A' if self.lines else '')+''.join('\r\x1b[2K'+r+'\n' for r in rows)); self.stream.flush(); self.lines=len(rows)

    def finish(self):
        self.lines=0

    def watch(self, call, apply=False):
        if not self.enabled: return call()
        stop=threading.Event()
        def update():
            while not stop.is_set():
                try: self.draw(memory(), 'APPLY: observing' if apply else 'DRY RUN: scanning')
                except (OSError,ValueError,KeyError): pass
                stop.wait(.25)
        t=threading.Thread(target=update,daemon=True); t.start()
        try: return call()
        finally: stop.set(); t.join(); self.finish()
