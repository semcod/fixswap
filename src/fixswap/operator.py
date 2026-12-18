"""Bounded, read-only operator session; all observations and decisions use URI Bus."""
import threading, uuid
from collections import deque, Counter
from .governance import event

class Operator:
    def __init__(self, factory, state):
        self.factory, self.state = factory, state
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = None
        self.rows = deque(maxlen=120)
        self.correlation = ''
    def emit(self, kind, data):
        with self.lock:
            self.rows.append(event(kind, data, self.correlation))
    def start(self, reserve, profile):
        if type(reserve) is not int or not 5 <= reserve <= 80 or profile not in ('ai','desktop','server','embedded'):
            raise ValueError('invalid configuration')
        with self.lock:
            if self.thread and self.thread.is_alive(): raise ValueError('already running')
            self.stop_event.clear(); self.rows.clear(); self.correlation = str(uuid.uuid4())
            self.thread = threading.Thread(target=self.run,args=(reserve,profile),daemon=True)
            self.thread.start()
    def run(self,reserve,profile):
        prev=None
        try:
            with self.factory(self.state) as s:
                cfg=s.call('setup/recommend',{'reserve':reserve,'profile':profile})['result']['policy']
            opts=dict(reserve=reserve,low=cfg['low'],high=cfg['high'],hysteresis=cfg['hysteresis'],psi_max=cfg['psi_full_max'])
            while not self.stop_event.is_set():
                with self.factory(self.state) as s:
                    sample=s.call('memory/observe',{})['result']
                    decision=s.call('policy/decide',{'sample':sample,'previous':prev,'policy':opts})['result']
                self.emit('auto.decision',dict(decision,sample=sample,apply=False)); prev=sample
                self.stop_event.wait(5)
        except Exception as e:
            self.emit('auto.error',{'error':type(e).__name__})
        finally: self.emit('auto.stopped',{})
    def stop(self): self.stop_event.set()
    def status(self):
        with self.lock:
            rows=list(self.rows)
            return {'running':bool(self.thread and self.thread.is_alive()),'apply':False,'events':rows,'counts':dict(Counter(r['type'] for r in rows))}
