"""Bounded adaptive polling; no cached safety measurements."""
class Cadence:
    def __init__(self, base=5):
        self.base = base
        self.stable = 0

    def next(self, sample, decision, reserve, pending=False):
        urgent = (pending or decision['mode'] != 'NORMAL' or
                  sample['ram'] < reserve + 5 or sample['mempsi'] >= 1 or
                  sample['iopsi'] >= 1 or sample['cpupsi'] >= 25 or
                  decision['target'] != sample['current'])
        if urgent:
            self.stable = 0
            return min(self.base, 2)
        self.stable = min(3, self.stable + 1)
        return min(30, self.base * 2 ** (self.stable - 1))
