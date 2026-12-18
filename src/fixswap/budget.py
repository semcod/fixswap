"""Soft resource budget; never suppress safety checks or rollback."""
import os
import time
from pathlib import Path

class Budget:
    def __init__(self, cpu=5, rss_mib=96, clock=time.monotonic, cpu_clock=time.process_time, rss=None):
        if not 0 < cpu <= 100 or not 1 <= rss_mib <= 4096:
            raise ValueError('invalid resource budget')
        self.cpu, self.rss_mib = cpu, rss_mib
        self.clock, self.cpu_clock = clock, cpu_clock
        self.rss = rss or self.read_rss
        self.last = (clock(), cpu_clock())

    @staticmethod
    def read_rss():
        for line in Path('/proc/self/status').read_text().splitlines():
            if line.startswith('VmRSS:'):
                return int(line.split()[1])/1024
        raise ValueError('VmRSS unavailable')

    def sample(self):
        now, used = self.clock(), self.cpu_clock()
        elapsed = now-self.last[0]
        cpu = max(0,100*(used-self.last[1])/elapsed) if elapsed>=1 else None
        if elapsed>=1: self.last=(now,used)
        try: rss=self.rss()
        except (OSError,ValueError): rss=None
        blocked = rss is None or rss>self.rss_mib or (cpu is not None and cpu>self.cpu)
        return dict(cpu_percent_one_core=cpu,rss_mib=rss,blocked=blocked,cpu_limit=self.cpu,rss_limit_mib=self.rss_mib)
