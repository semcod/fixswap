"""Conservative reactive controller. Opt-in bounded page-in; no process termination."""
import argparse, json, os, time, uuid, signal, fcntl
from pathlib import Path
from . import SWAPPINESS
from .cadence import Cadence
from .budget import Budget
from .governance import event, append, load_policy

def pairs(path):
    return {x[0].rstrip(':'):int(x[1]) for line in Path(path).read_text().splitlines() if len(x:=line.split())>=2}

def psi(kind, mode):
    for line in Path('/proc/pressure/'+kind).read_text().splitlines():
        if line.startswith(mode+' '): return float(dict(x.split('=') for x in line.split()[1:])['avg10'])
    raise ValueError('missing PSI')

def sample():
    m=pairs('/proc/meminfo'); v=pairs('/proc/vmstat')
    return dict(t=time.monotonic(), ram=100*m['MemAvailable']/m['MemTotal'], swap=100*(m['SwapTotal']-m['SwapFree'])/max(1,m['SwapTotal']), swap_total=m['SwapTotal'], pin=v['pswpin'], pout=v['pswpout'], oom=v['oom_kill'], mempsi=psi('memory','full'), iopsi=psi('io','full'), cpupsi=psi('cpu','some'), current=int(SWAPPINESS.read_text()))

def decide(s, prev=None, reserve=20, low=1, high=60, hysteresis=5, psi_max=5):
    ids=[]; ram=s['ram']; target=s['current']; mode='NORMAL'; blocked=False
    if s['swap_total']==0: ids.append('SWP-003')
    if s['swap']>=90: ids.append('SWP-002')
    if ram<reserve: ids.append('MEM-002'); target=high; mode='PRESSURE'
    elif ram>=reserve+hysteresis: target=low
    if ram<5: ids.append('MEM-003'); mode='EMERGENCY'; blocked=True
    if ram>=reserve+hysteresis and s['swap']>=25: ids.append('MEM-001')
    if s['mempsi']>=psi_max: ids.append('PSI-001'); blocked=True
    if s['iopsi']>=5: ids.append('PSI-002'); blocked=True
    if s['cpupsi']>=50: ids.append('CPU-001'); blocked=True
    if prev:
        dt=max(.001,s['t']-prev['t']); scale=os.sysconf('SC_PAGE_SIZE')/1048576/dt
        if (prev['ram']-ram)/dt>=2: ids.append('MEM-004'); blocked=True
        if min(s['pin']-prev['pin'],s['pout']-prev['pout'])*scale>=4: ids.append('SWP-001'); blocked=True
        if s['oom']>prev['oom']: ids.append('OOM-001'); blocked=True; mode='EMERGENCY'
    if blocked:
        if mode!='EMERGENCY': mode='PROTECT'
        target=s['current'] # do not experiment under acute pressure
    if not s['swap_total']: target=s['current']
    return dict(mode=mode, anomalies=ids,target=target,reclaim_allowed=False, recommendation='manual review of swapped processes' if 'MEM-001' in ids and not blocked else None)

def main(argv):
    p=argparse.ArgumentParser(); p.add_argument('--reserve',type=int,default=20); p.add_argument('--interval',type=int,default=5); p.add_argument('--apply',action='store_true'); p.add_argument('--once',action='store_true'); p.add_argument('--event-log'); p.add_argument('--policy-file'); p.add_argument('--uri-state',default=os.environ.get('FIXSWAP_URI_STATE','.fixswap-uribus')); p.add_argument('--reclaim-pid',type=int,action='append',default=[]); p.add_argument('--discover',action='store_true'); p.add_argument('--hardware',action='store_true'); p.add_argument('--profile',choices=['desktop','ai','server','embedded'],default='desktop'); p.add_argument('--adaptive',action='store_true'); p.add_argument('--event-driven',action='store_true'); p.add_argument("--resource-budget",action="store_true"); p.add_argument("--budget-cpu",type=float,default=5); p.add_argument("--budget-rss",type=int,default=96); p.add_argument("--recover-swap",action="store_true"); p.add_argument("--identities",type=json.loads,default=None); p.add_argument("--adaptive-rate",action="store_true"); p.add_argument("--backend",choices=["auto","pread","process-vm-readv"],default="auto"); p.add_argument("--rate-mib",type=int,default=4); p.add_argument("--max-rate-mib",type=int,default=16); p.add_argument("--recover-budget-mib",type=int,default=16); p.add_argument("--recover-batch-mib",type=int,default=16); p.add_argument("--no-ui",action="store_true"); a=p.parse_args(argv)
    if not 5<=a.reserve<=80 or not 1<=a.interval<=3600: p.error('invalid range')
    if a.identities is not None and not isinstance(a.identities,list): p.error('--identities must be a JSON list')
    if a.recover_swap and not a.identities: p.error('--recover-swap requires --identities JSON list')
    if not 1<=a.rate_mib<=a.max_rate_mib<=16 or not 1<=a.recover_budget_mib<=32768 or not 1<=a.recover_batch_mib<=64: p.error('invalid recovery range')
    cfg=load_policy(a.policy_file) if a.policy_file else {}; opts=dict(reserve=cfg.get('reserve',a.reserve),low=cfg.get('low',1),high=cfg.get('high',60),hysteresis=cfg.get('hysteresis',5),psi_max=cfg.get('psi_full_max',5))
    from .terminal import Dashboard
    from . import memory
    ui=Dashboard(opts["reserve"],enabled=not a.no_ui and not __import__("sys").stdout.isatty())
    cadence=Cadence(a.interval)
    try: budget=Budget(a.budget_cpu,a.budget_rss) if a.resource_budget else None
    except ValueError as e: p.error(str(e))
    history=[]; lock=None; original=None; last=None; prev=None; changed=-1e9; correlation=str(uuid.uuid4()); stop=False
    def emit(kind,data):
        row=event(kind,data,correlation); row['process_uri']='proc://fixswap/memory/auto'; print(json.dumps(row),flush=True)
        if a.event_log: append(a.event_log,row)
    def halt(*_):
        nonlocal stop; stop=True
    def toggle_pause(*_):
        nonlocal paused; paused=not paused
    signal.signal(signal.SIGTERM,halt); signal.signal(signal.SIGINT,halt)
    if hasattr(signal,'SIGUSR1'): signal.signal(signal.SIGUSR1,toggle_pause)
    if a.apply:
        if os.geteuid()!=0 or not os.access(SWAPPINESS,os.W_OK): p.error('SYS-001: writable host sysctl and root required')
        lock=os.open('/run/fixswap-auto.lock',os.O_CREAT|os.O_NOFOLLOW|os.O_RDWR,0o600)
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError: os.close(lock); p.error('another auto instance running')
    last_discovery=-1e9; session=None; last_reclaim=-1e9; recovery=None; reclaim_delay=60; pending=None; pressure_wait=None; paused=False; last_paused_emit=False; recovery_cumulative=0; recovery_backend=None
    if a.recover_swap:
        try:
            from .page_recovery import resolve_backend
            recovery_backend=resolve_backend(a.backend)
        except ValueError as e: p.error(str(e))
    try:
        from .bus import Session
        session=Session(a.uri_state,a.apply).__enter__()
        if a.apply:
            from .recovery import Recovery
            state=Path("/var/lib/fixswap")
            state.mkdir(mode=0o700,exist_ok=True)
            st=state.lstat()
            if state.is_symlink() or not state.is_dir() or st.st_uid!=0 or st.st_mode & 0o077: raise PermissionError("unsafe recovery state directory")
            recovery=Recovery(state / "rollback.json", SWAPPINESS)
            result=recovery.recover(lambda target,expected: session.call("swap/restore",dict(target=target,expected=expected)))
            emit("auto.recovery", {"result":result})
            if result=="conflict": raise ValueError("unresolved recovery conflict")
        if a.hardware:
            if a.policy_file: raise ValueError("choose hardware or explicit policy")
            setup=session.call("setup/recommend",{"reserve":a.reserve,"profile":a.profile})["result"]
            emit("setup.recommended",setup)
            if a.apply and not setup["host_auto_eligible"]: raise ValueError("hardware profile disallows host changes")
            opts.update(low=setup["policy"]["low"],high=setup["policy"]["high"])
        identities={pid:session.call('process/identity',{'pid':pid})['result'] for pid in a.reclaim_pid}
        if a.event_driven and not a.once:
            from .pressure_wait import PressureWait
            pressure_wait=PressureWait()
            emit("auto.psi.subscription", {"active":list(pressure_wait.fds.values()),"errors":pressure_wait.errors})
        while not stop:
            try: s=session.call('memory/observe',{})['result'] if session else sample()
            except (OSError,ValueError,KeyError) as e:
                emit('auto.degraded',{'anomalies':['SYS-002'],'error':str(e)}); break
            if pending is not None:
                try:
                    after=session.call('reclaim/observe',pending['identity_args'])['result']
                    feedback=session.call('reclaim/evaluate',dict(before=pending['before'],after=after,system_before=pending['system'],system_after=s,advised_bytes=pending['bytes'],reserve=opts['reserve'],psi_max=opts['psi_max'],cooldown=reclaim_delay))['result']
                    reclaim_delay=feedback['cooldown']
                    emit('auto.reclaim.feedback',feedback)
                except (OSError,ValueError,RuntimeError,KeyError) as e:
                    reclaim_delay=300
                    emit('auto.reclaim.feedback.error',{'error':str(e)})
                    a.reclaim_pid=[]
                pending=None
            if original is None: original=s['current']
            d=session.call('policy/decide',{'sample':s,'previous':prev,'policy':opts})['result'] if session else decide(s,prev,**opts)
            history.append(s)
            history=history[-3:]
            if len(history)==3 and history[0]['current']==history[1]['current']!=s['current']:
                from .feedback import evaluate
                try:
                    outcome=session.call('feedback/evaluate',dict(zip(('a','b','c'),history),reserve=opts['reserve']))['result']
                    emit('auto.feedback',outcome)
                    if outcome['outcome']=='worse':
                        d['anomalies'].append('FBK-001')
                        d['target']=s['current']
                        d['recommendation']='observed deterioration; pause tuning and inspect workload'
                        changed=s['t']
                except ValueError: pass
            if last is not None and s['current']!=last:
                emit('auto.conflict',{'anomalies':['CFG-001']}); last=None; break
            if d['target']!=s['current'] and s['t']-changed<30:
                d['target']=s['current']; d['anomalies'].append('SYS-004')
            usage=budget.sample() if budget else None
            limited=bool(usage and usage['blocked'])
            if usage is not None:
                d['controller_usage']=usage
                if limited: d['anomalies'].append('RES-001')
            emit('auto.decision',dict(sample=s,apply=a.apply,**d))
            if ui.enabled:
                ui.draw(memory(), ('APPLY ' if a.apply else 'DRY RUN ')+d['mode'], f"Swappiness {s['current']} -> {d['target']} | {','.join(d['anomalies'])}")
            if a.apply and d['target']!=s['current']:
                if int(SWAPPINESS.read_text())!=s['current']: emit('auto.conflict',{'anomalies':['CFG-001']}); last=None; break
                if recovery: recovery.prepare(original,s['current'],d['target'])
                if session: session.call('swap/configure',{'target':d['target'],'expected':s['current']})
                else: SWAPPINESS.write_text(str(d['target']))
                last=d['target']; changed=s['t']
                if int(SWAPPINESS.read_text())!=last: raise OSError('verification failed')
                emit('auto.applied',{'value':last})
            if not limited and a.discover and 'MEM-001' in d['anomalies'] and d['mode']=='NORMAL' and s['t']-last_discovery>=60:
                last_discovery=s['t']
                emit('auto.candidates',{'candidates':session.call('process/rank',{})['result'],'apply':False})
            if not limited and a.reclaim_pid and s['t']-last_reclaim>=reclaim_delay and d['target']==s['current'] and s['t']-changed>=30:
                reaction=session.call('policy/react',{'sample':s,'decision':d,'pids':a.reclaim_pid,'reserve':opts['reserve'],'hysteresis':opts['hysteresis'],'batch_max_mib':cfg.get('batch_max_mib',64),'psi_max':opts['psi_max']})['result']
                if reaction['action']:
                    last_reclaim=s['t']
                    reaction['args']['expected_identity']=identities[reaction['args']['pid']]
                    emit('auto.reclaim.plan',reaction)
                    try:
                        identity_args={'pid':reaction['args']['pid'],'expected_identity':reaction['args']['expected_identity']}
                        before=session.call('reclaim/observe',identity_args)['result'] if a.apply else None
                        result=session.call(reaction['action'],reaction['args'])['result']
                        emit('auto.reclaim.result',result)
                        if a.apply:
                            pending=dict(identity_args=identity_args,before=before,system=s,bytes=result['advised_bytes'])
                    except (OSError,ValueError,RuntimeError,AttributeError) as e:
                        emit('auto.reclaim.error',{'error':str(e)})
                        a.reclaim_pid=[]
                    else:
                        # Rotate explicit allowlist to avoid starving later processes.
                        a.reclaim_pid=a.reclaim_pid[1:]+a.reclaim_pid[:1]
            if a.recover_swap and not limited:
                if paused:
                    if not last_paused_emit:
                        emit('auto.recovery.paused',{'backend':recovery_backend,'cumulative_recovered_mib':round(recovery_cumulative/1048576,3)})
                        last_paused_emit=True
                elif not stop:
                    if last_paused_emit:
                        emit('auto.recovery.resumed',{'backend':recovery_backend})
                        last_paused_emit=False
                    try:
                        from .multi_recovery import multi
                        def progress(row):
                            emit('auto.swap_recovery.progress',row)
                        result=multi(session.call,a.identities,total_mib=a.recover_budget_mib,reserve=opts['reserve'],batch_mib=a.recover_batch_mib,rate_mib=a.rate_mib,max_rate_mib=a.max_rate_mib,backend=recovery_backend,apply=a.apply,progress=progress,until_reserve=True)
                        recovered=int(result.get('observed_bytes',0))
                        recovery_cumulative+=recovered
                        swap_used_mib=s.get('swap_total',0)*s.get('swap',0)/100/1024
                        report=dict(apply=a.apply,backend=recovery_backend,attempted_mib=result.get('attempted_mib',0),recovered_bytes=recovered,recovered_mib=round(recovered/1048576,3),cumulative_recovered_mib=round(recovery_cumulative/1048576,3),stop=result.get('stop'),eligible=result.get('eligible',0),swap_used_mib=round(swap_used_mib,2),eta_seconds=round(swap_used_mib/a.rate_mib,2) if a.rate_mib>0 else None,results=result.get('results',[]))
                        emit('auto.swap_recovery',report)
                        if ui.enabled:
                            eta=report.get('eta_seconds'); eta_text=f"{eta/60:.1f} min" if isinstance(eta,(int,float)) else 'n/a'
                            ui.draw(memory(),('APPLY ' if a.apply else 'DRY RUN ')+'RECOVER',f"Recovered {report['cumulative_recovered_mib']:.1f} MiB | attempted {report['attempted_mib']} MiB | ETA {eta_text} | {report['stop']}")
                    except (OSError,ValueError,RuntimeError,KeyError,AttributeError) as e:
                        emit('auto.swap_recovery.error',{'error':str(e)})
                        a.recover_swap=False
            prev=s
            if a.once: break
            delay=cadence.next(s,d,opts['reserve'],pending is not None) if a.adaptive else a.interval
            if a.recover_swap and a.apply and not paused:
                delay=min(delay,1)
            if pressure_wait is not None:
                reason=pressure_wait.wait(delay, lambda: stop)
                if reason not in ("timer", "stop"):
                    emit("auto.psi.wakeup", {"source":reason})
                continue
            deadline=time.monotonic()+delay
            while not stop and time.monotonic()<deadline:
                time.sleep(min(0.25,max(0,deadline-time.monotonic())))
    except OSError as e: emit('auto.error',{'anomalies':['SYS-003'],'error':str(e)}); raise
    finally:
        try:
            if recovery is not None and last is not None:
                result=recovery.recover(lambda target,expected: session.call('swap/restore',dict(target=target,expected=expected)))
                emit('auto.recovery',{'result':result})
        finally:
            if pressure_wait is not None: pressure_wait.close()
            if lock is not None: os.close(lock)
            if session is not None: session.__exit__(None,None,None)
