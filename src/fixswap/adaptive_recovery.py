"""Conservative feedback for bounded recovery; never raises calibration ceiling."""
import math

class Feedback:
    def __init__(self):
        self.cap = 1
        self.good = 0

    def select(self, ceiling):
        return min(self.cap, ceiling)

    def reset(self):
        self.cap = 1
        self.good = 0

    def update(self, used, gain, elapsed, baseline, after, rate):
        efficiency = min(1.0, gain / (used * 1048576)) if used else 0.0
        throughput = gain / 1048576 / elapsed if elapsed > 0 else 0.0
        before_net = baseline.get('net_decrease_mib_s')
        after_net = after.get('net_decrease_mib_s')
        valid = all(type(x) in (int,float) and math.isfinite(x) for x in (before_net,after_net))
        delta = after_net-before_net if valid else None
        if after.get('mode') != 'recover' or not valid or delta <= 0 or efficiency < .5:
            self.cap=max(1,rate//2); self.good=0; reason='backoff'
        elif efficiency >= .8 and throughput >= rate*.5:
            self.good+=1; reason='hold'
            if self.good>=2:
                self.cap=min(4,rate*2); self.good=0; reason='increase'
        else:
            self.good=0; reason='hold'
        return dict(confirmed_fraction=efficiency,confirmed_mib_s=throughput,net_delta_mib_s=delta,next_cap_mib=self.cap,reason=reason,causal_attribution=False)
