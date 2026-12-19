from .recovery_window import assess as window_assess
from .snapshot_request import request as snapshot_request
"""Explicit URI Bus adapter; no fallback to unaudited execution."""
import argparse, json, os, uuid
from contextlib import ExitStack, closing
from . import memory, SWAPPINESS, candidates
from .auto import sample, decide
from .feedback import evaluate
from .reclaim import run
from .page_recovery import recover as recover_pages
from .reactive import plan
from .identity import identity
from .sensitive_guard import assess as sensitive_assess
from .setup import inventory, recommend
from .benchmark import rank
from .probe import probe
from .autotune import tune
from .workloads import inventory as workloads
from .ranking import rank_processes
from .reclaim_feedback import observe as reclaim_observe, evaluate as reclaim_evaluate
from .integrations import inventory as integrations, unload
from .deployment import registry
from .uncrash_bridge import status as protection_status, advice as protection_advice
from .snapshot_receipt import validate as validate_receipt
from .uncrash_transport import exchange
PREFIX='proc://fixswap/'

from .kernel_guard import assess
from .calibration import assess as calibration_assess
from .cgroup_guard import assess as cgroup_assess
from .slab_analyzer import analyze as slab_analyze
from .recovery_score import report as recovery_score
from .workload_classifier import inventory as classify_workloads

from .session_protection import report as session_protection

from .storage import topology as storage_topology, assess as storage_assess

def handlers(apply=False):
    def status(a,e): return memory()
    def observe(a,e): return sample()
    def decision(a,e): return decide(a['sample'],a.get('previous'),**a.get('policy',{}))
    def feedback(a,e): return evaluate(a['a'],a['b'],a['c'],a.get('reserve',20))
    def configure(a,e):
        target=a['target']; expected=a['expected']
        if type(target) is not int or not 0<=target<=200: raise ValueError('unsupported target')
        current=int(SWAPPINESS.read_text())
        if current!=expected: raise ValueError('configuration conflict')
        if apply and target!=current:
            if os.geteuid()!=0: raise PermissionError('root required')
            SWAPPINESS.write_text(str(target))
            if int(SWAPPINESS.read_text())!=target: raise OSError('verification failed')
        return {'previous':current,'target':target,'apply':apply}
    def reclaim(a,e):
        if set(a)-{'pid','reserve','batch','limit','interval','expected_identity'}: raise ValueError('unknown arguments')
        return run(**a,apply=apply)
    return {'policy/window':(lambda a,e: window_assess(**a),'reader'),'storage/topology':(lambda a,e: storage_topology(),'reader'),'storage/assess':(lambda a,e: storage_assess(**a),'reader'),'policy/calibrate':(lambda a,e: calibration_assess(**a),'reader'),'protection/sessions':(lambda a,e: session_protection(**a),'reader'),'workload/protection':(lambda a,e: sensitive_assess(a['pid'],identity(a['pid'])),'reader'),'workload/score':(lambda a,e: recovery_score(limit=a.get('limit',20),min_swap_mib=a.get('min_swap_mib',16)),'reader'),'workload/classify':(lambda a,e: classify_workloads(limit=a.get('limit',20),min_swap_mib=a.get('min_swap_mib',16)),'reader'),'cgroup/assess':(lambda a,e: cgroup_assess(a['pid'],a.get('required_bytes',0)),'reader'),'slab/analyze':(lambda a,e: slab_analyze(limit=a.get('limit',20)),'reader'),'kernel/assess':(lambda a,e: assess(**a),'reader'),'protection/exchange':(lambda a,e: exchange(**a),'operator'),'protection/receipt':(lambda a,e: validate_receipt(a['request'],a['receipt']),'reader'),'protection/request':(lambda a,e: snapshot_request(**a),'reader'),'protection/status':(lambda a,e: protection_status(),'reader'),'protection/plan':(lambda a,e: protection_advice(**a),'reader'),'pages/recover':(lambda a,e: recover_pages(**a,apply=apply),'operator'),'policy/registry':(lambda a,e: registry(**a),'operator'),'workload/services':(lambda a,e: integrations(),'reader'),'ollama/unload':(lambda a,e: unload(**a,apply=apply),'operator'),'reclaim/observe':(lambda a,e: reclaim_observe(**a),'reader'),'reclaim/evaluate':(lambda a,e: reclaim_evaluate(**a),'reader'),'process/rank':(lambda a,e: rank_processes(**{k:v for k,v in a.items() if k in ('limit','min_swap_mib','pids')}),'reader'),'workload/inventory':(lambda a,e: workloads(),'reader'),'policy/autotune':(lambda a,e: tune(inventory(),**a),'reader'),'benchmark/probe':(lambda a,e: probe(**a),'reader'),'benchmark/rank':(lambda a,e: rank(**a),'reader'),'swap/top':(lambda a,e: sorted(candidates(),key=lambda x:x['swap_kib'],reverse=True)[:20],'reader'),'setup/inventory':(lambda a,e: inventory(),'reader'),'setup/recommend':(lambda a,e: recommend(inventory(),**a),'reader'),'process/identity':(lambda a,e: identity(a['pid']),'reader'),'policy/react':(lambda a,e: plan(**a),'reader'),'memory/status':(status,'reader'),'memory/observe':(observe,'reader'),'policy/decide':(decision,'reader'),'feedback/evaluate':(feedback,'reader'),'swap/configure':(configure,'operator'),'swap/restore':(configure,'operator'),'swap/reclaim':(reclaim,'operator')}

class Session:
    def __init__(self,path,apply=False): self.path=path; self.apply=apply
    def __enter__(self):
        from uribus import UriBus,UrtLogStore
        self.stack=ExitStack()
        try:
            store=self.stack.enter_context(closing(UrtLogStore(self.path)))
            self.bus=self.stack.enter_context(closing(UriBus(store)))
            for name,(handler,role) in handlers(self.apply).items(): self.bus.register_handler(PREFIX+name,handler,allowed_roles=(role,))
            return self
        except BaseException: self.stack.close(); raise
    def __exit__(self,*args): return self.stack.__exit__(*args)
    def call(self,name,args):
        role=handlers(self.apply)[name][1]
        return self.bus.call(PREFIX+name,args,actor=f'local:uid:{os.getuid()}',roles=(role,),idempotency_key=str(uuid.uuid4()))

def main(argv):
    p=argparse.ArgumentParser(); p.add_argument('uri'); p.add_argument('--args',default='{}'); p.add_argument('--state',default='.fixswap-uribus'); a=p.parse_args(argv)
    if not a.uri.startswith(PREFIX) or a.uri[len(PREFIX):] not in handlers(): p.error('unknown URI')
    try:
        args=json.loads(a.args)
        if not isinstance(args,dict): raise ValueError('arguments must be object')
        with Session(a.state) as s: print(json.dumps(s.call(a.uri[len(PREFIX):],args),indent=2))
    except (ImportError,ValueError,OSError) as e: p.exit(1,f'URI bus: {e}\n')
