"""Loopback-only, read-only browser configurator."""
import argparse, json, secrets, webbrowser, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from .setup import inventory, recommend

PAGE = '''<!doctype html><html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fixswap</title><style>
body{font:16px system-ui;background:#f4f6f8;color:#18212c;max-width:900px;margin:40px auto;padding:0 20px}section{background:white;border:1px solid #dce1e6;border-radius:12px;padding:24px;margin:16px 0}h1{font-size:32px}label{display:block;margin:16px 0}select,input,button{font:inherit}input[type=range]{width:100%}button{padding:10px 16px;border:0;border-radius:7px;background:#176b59;color:white;cursor:pointer}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef2f4;padding:16px;border-radius:8px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:16px}.metric{font-size:25px;font-weight:600}small{color:#52606d}</style><h1>Fixswap <small>Konfigurator</small></h1><p>Dobierz politykę pamięci do rzeczywistych zasobów maszyny.</p><section><div id="hardware" class="grid">Odczyt zasobów…</div><label>Profil <select id="profile"><option value="ai">AI / LLM</option><option value="desktop">Desktop</option><option value="server">Server</option><option value="embedded">Embedded</option></select></label><label>Rezerwa RAM: <strong id="percent">20%</strong><input id="reserve" type="range" min="5" max="80" value="20"></label><button id="refresh">Przelicz / odśwież</button></section><section><h2>Monitoring na żywo</h2><div id="live" class="grid"></div><p id="liveError" role="alert"></p><canvas id="history" width="720" height="160" style="width:100%" aria-label="Historia dostępnego RAM i zajętości SWAP"></canvas><small>RAM dostępny (zielony), SWAP zajęty (pomarańczowy), ostatnie 60 próbek</small><h3>Procesy w SWAP</h3><pre id="processes"></pre><button id="scan">Odśwież procesy</button></section><section><h2>Rekomendacja</h2><div id="result" class="grid"></div><p id="notes"></p><button id="download" disabled>Pobierz policy.json</button><h3>Polecenie CLI (symulacja)</h3><pre id="command"></pre><h3>Polityka DSL / JSON</h3><pre id="policy"></pre><p id="error" role="alert"></p></section><section><h2>Auto – symulacja</h2><button id="startAuto">Start</button> <button id="stopAuto">Stop</button><pre id="autoState"></pre></section><section><h2>Anomalie i diagnostyka</h2><p id="diagMode" role="status">Uruchom symulację Auto, aby zebrać dane.</p><div id="diagRows"></div><pre id="diagHistory"></pre><button id="diagExport">Pobierz raport JSON</button></section><section><h2>Obciążenia AI i kontenery</h2><button id="workScan">Skanuj obciążenia</button><pre id="workResult"></pre></section><section><h2>Benchmark obserwacyjny</h2><p>Ranking rzeczywistych próbek Auto, bez zmiany ustawień.</p><button id="rankRun">Oblicz ranking</button><pre id="rankResult"></pre></section><section><h2>Autotune i plan odzyskiwania</h2><p>Ranking obserwacyjny, bez zmian jądra. PID opcjonalny, wyłącznie do symulacji.</p><label>PID <input id="tunePid" type="number" min="2" step="1"></label><button id="tuneRun">Oblicz plan</button><button id="tuneDownload" disabled>Pobierz politykę Autotune</button><pre id="tuneResult"></pre></section><section><h2>Konsola NL / DSL / URI</h2><label>Tryb <select id="consoleMode"><option>nl</option><option>dsl</option><option>uri</option></select></label><label>Polecenie <input id="consoleText" maxlength="512" value="Pokaż stan pamięci" style="width:95%"></label><button id="consoleRun">Wykonaj odczyt</button><pre id="consoleResult"></pre><small>Wyłącznie odczyt i planowanie; bez zmian jądra.</small></section><small>Tryb tylko do odczytu. Nie zmienia ustawień jądra. Wyniki są heurystyczne.</small><section><h2>Usługa systemowa (rzeczywiste zmiany)</h2><button id="realStart" type="button">Start rzeczywisty</button> <button id="realStop" type="button">Stop i przywróć</button> <button id="realStatus" type="button">Status</button><pre id="realResult"></pre></section><script nonce="NONCE">
const $=id=>document.getElementById(id);let policy=null,seq=0;const gib=n=>(n/1073741824).toFixed(2)+' GiB';function metrics(el,items){el.replaceChildren();for(const [k,v] of items){const d=document.createElement('div'),s=document.createElement('small'),b=document.createElement('div');s.textContent=k;b.className='metric';b.textContent=v;d.append(s,b);el.append(d)}}async function update(){const id=++seq,p=$('profile').value,r=$('reserve').value;$('percent').textContent=r+'%';$('download').disabled=true;try{const response=await fetch('api/recommend?profile='+p+'&reserve='+r,{cache:'no-store'});const x=await response.json();if(id!==seq)return;if(!response.ok)throw Error(x.error);const h=x.resources;metrics($('hardware'),[['RAM fizyczny',gib(h.ram_bytes)],['Limit RAM',gib(h.effective_bytes)],['RAM dostępny (host)',gib(h.available_bytes)],['CPU',h.cpu],['SWAP',h.swaps.map(s=>s.medium).join(', ')||'brak']]);metrics($('result'),[['Rezerwa',x.reserve_gib+' GiB'],['Swappiness',x.policy.low+'–'+x.policy.high],['zRAM (kandydat)',x.zram_candidate_gib+' GiB'],['SWAP dyskowy',x.disk_swap_candidate_gib+' GiB'],['Kompresja',x.compression_candidate],['Tryb',x.host_auto_eligible?'Kandydat auto':'Monitoring']]);$('notes').textContent=x.notes.join(' • ');policy=x.policy;$('policy').textContent=JSON.stringify(policy,null,2);$('command').textContent='fixswap auto --hardware --profile '+p+' --reserve '+r;$('error').textContent='';$('download').disabled=false}catch(e){if(id===seq){$('error').textContent=e.message;policy=null;$('result').replaceChildren();$('policy').textContent='';$('command').textContent='';}}} $('profile').onchange=update;$('reserve').oninput=update;$('refresh').onclick=update;$('download').onclick=()=>{if(!policy)return;const u=URL.createObjectURL(new Blob([JSON.stringify(policy,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='policy.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};update();
let tuned=null; $('tuneRun').onclick=async()=>{ $('tuneDownload').disabled=true;tuned=null;try{const p=$('profile').value,r=$('reserve').value,pid=$('tunePid').value;const x=await query('autotune?profile='+p+'&reserve='+r+(pid?'&pid='+encodeURIComponent(pid):''));$('tuneResult').textContent=JSON.stringify(x,null,2);tuned=x.autotune.policy;$('tuneDownload').disabled=false}catch(e){$('tuneResult').textContent=e.message}};$('tuneDownload').onclick=()=>{if(!tuned)return;const u=URL.createObjectURL(new Blob([JSON.stringify(tuned,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='autotune-policy.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};
const history=[];async function query(path){const r=await fetch('api/'+path,{cache:'no-store'});const x=await r.json();if(!r.ok)throw Error(x.error);return x}async function live(){try{const x=await query('observe');metrics($('live'),[['RAM dostępny',x.ram.toFixed(1)+'%'],['SWAP zajęty',x.swap.toFixed(1)+'%'],['PSI pamięci',x.mempsi+'%'],['PSI I/O',x.iopsi+'%'],['Swappiness',x.current]]);history.push(x);if(history.length>60)history.shift();const c=$('history'),g=c.getContext('2d');g.clearRect(0,0,c.width,c.height);for(const [key,color] of [['ram','#176b59'],['swap','#b66a12']]){g.beginPath();g.strokeStyle=color;g.lineWidth=2;history.forEach((v,i)=>{const a=i*c.width/59,b=c.height*(1-v[key]/100);if(i===0)g.moveTo(a,b);else g.lineTo(a,b)});g.stroke()}$('liveError').textContent=''}catch(e){$('liveError').textContent='Monitoring: '+e.message;$('live').replaceChildren()}finally{setTimeout(live,5000)}}async function scan(){try{const rows=await query('top');$('processes').textContent=rows.map(x=>`${x.pid}  ${x.name}  ${(x.swap_kib/1024).toFixed(1)} MiB`).join('\\n')||'Brak procesów z VmSwap'}catch(e){$('processes').textContent=e.message}}$('workScan').onclick=async()=>{try{$('workResult').textContent=JSON.stringify(await query('workloads'),null,2)}catch(e){$('workResult').textContent=e.message}};$('scan').onclick=scan;live();scan();async function autoStatus(){try{$('autoState').textContent=JSON.stringify(await query('auto'),null,2)}catch(e){$('autoState').textContent=e.message}finally{setTimeout(autoStatus,5000)}}async function control(action){try{const r=await fetch('api/auto/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(action==='start'?{reserve:Number($('reserve').value),profile:$('profile').value}:{})});const x=await r.json();if(!r.ok)throw Error(x.error);$('autoState').textContent=JSON.stringify(x,null,2)}catch(e){$('autoState').textContent=e.message}}$('startAuto').onclick=()=>control('start');$('stopAuto').onclick=()=>control('stop');autoStatus();$('consoleRun').onclick=async()=>{try{const r=await fetch('api/console',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({mode:$('consoleMode').value,text:$('consoleText').value})});const x=await r.json();$('consoleResult').textContent=JSON.stringify(x,null,2)}catch(e){$('consoleResult').textContent=e.message}};let diagnosticReport=null;async function diagnostics(){try{const x=await query('diagnostics');diagnosticReport=x;$('diagMode').textContent=x.latest?'Tryb: '+x.latest.mode+' | Docelowe swappiness: '+x.latest.target+' | Symulacja':'Brak próbek – uruchom Auto';$('diagRows').replaceChildren();for(const a of x.active){const p=document.createElement('p');p.textContent=a.severity.toUpperCase()+' · '+a.id+' · '+a.title+' — '+a.action;$('diagRows').append(p)}$('diagHistory').textContent=JSON.stringify({samples:x.samples,counts:x.counts,errors:x.errors},null,2)}catch(e){diagnosticReport=null;$('diagRows').replaceChildren();$('diagMode').textContent=e.message}finally{setTimeout(diagnostics,5000)}}$('diagExport').onclick=()=>{if(!diagnosticReport)return;const u=URL.createObjectURL(new Blob([JSON.stringify(diagnosticReport,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='diagnostics.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};diagnostics();$('rankRun').onclick=async()=>{try{$('rankResult').textContent=JSON.stringify(await query('benchmark'),null,2)}catch(e){$('rankResult').textContent=e.message}};async function real(action){try{if(action==='start'&&!confirm('Zastosować rzeczywiste zmiany swappiness?'))return;const r=action==='status'?await fetch('api/service'):await fetch('api/service/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(action==='start'?{reserve:Number($('reserve').value),profile:$('profile').value}:{})});$('realResult').textContent=JSON.stringify(await r.json(),null,2)}catch(e){$('realResult').textContent=e.message}}$('realStart').onclick=()=>real('start');$('realStop').onclick=()=>real('stop');$('realStatus').onclick=()=>real('status');;const panel=document.createElement('section');const heading=document.createElement('h2');heading.textContent='Unified diagnostics';panel.append(heading);const view=document.createElement('select');for(const name of ['kernel','slab','workloads','sessions','cgroup']){const opt=document.createElement('option');opt.value=name;opt.textContent=name;view.append(opt)}const pid=document.createElement('input');pid.type='number';pid.min='1';pid.placeholder='PID (cgroup)';pid.setAttribute('aria-label','PID for cgroup');const run=document.createElement('button');run.textContent='Read diagnostics';const out=document.createElement('pre');out.style.whiteSpace='pre-wrap';panel.append(view,pid,run,out);document.body.prepend(panel);run.onclick=async()=>{run.disabled=true;out.textContent='Reading…';try{const path='dashboard/'+view.value+(view.value==='cgroup'?'?pid='+encodeURIComponent(pid.value):'');out.textContent=JSON.stringify(await query(path),null,2)}catch(e){out.textContent=e.message}finally{run.disabled=false}};</script></html>'''

def create_server(port=0, state='.fixswap-uribus', session_factory=None):
    from urllib.parse import urlsplit, parse_qs
    if session_factory is None:
        from .bus import Session
        session_factory=Session
    token=secrets.token_urlsafe(24)
    from .operator import Operator
    # Serialize sessions across HTTP and worker to avoid concurrent store access.
    from contextlib import contextmanager
    lock=threading.Lock()
    raw_factory=session_factory
    @contextmanager
    def session_factory(state):
        with lock:
            with raw_factory(state) as session: yield session
    from .telemetry import TelemetryCache
    telemetry=TelemetryCache()
    operator=Operator(session_factory,state)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def reply(self,status,data,kind,nonce=''):
            self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('Content-Security-Policy',f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
        def do_POST(self):
            origin=f'http://127.0.0.1:{self.server.server_port}'
            if self.headers.get('Host')!=origin[7:] or self.headers.get('Origin')!=origin:
                return self.reply(403,b'{"error":"Forbidden"}','application/json')
            if self.path not in (f'/{token}/api/service/start',f'/{token}/api/service/stop',f'/{token}/api/auto/start',f'/{token}/api/auto/stop',f'/{token}/api/console'):
                return self.reply(404,b'{"error":"Not found"}','application/json')
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=1024 or self.headers.get('Content-Type')!='application/json': raise ValueError('invalid request')
                data=json.loads(self.rfile.read(n))
                if '/api/service/' in self.path:
                    from .worker import request
                    action=self.path.rsplit('/',1)[1]
                    if action=='start' and (not isinstance(data,dict) or set(data)!={'reserve','profile'}): raise ValueError('invalid parameters')
                    if action=='stop' and data!={}: raise ValueError('invalid parameters')
                    return self.reply(200,json.dumps(request(action,data)).encode(),'application/json')
                if self.path.endswith('/console'):
                    from .console import execute
                    with session_factory(state) as session:
                        result=execute(data,session)
                    return self.reply(200,json.dumps(result).encode(),'application/json')
                if self.path.endswith('/start'):
                    if not isinstance(data,dict) or set(data)!={'reserve','profile'}: raise ValueError('invalid parameters')
                    operator.start(**data)
                else:
                    if data!={}: raise ValueError('invalid parameters')
                    operator.stop()
                return self.reply(200,json.dumps(operator.status()).encode(),'application/json')
            except (ValueError,TypeError): return self.reply(400,b'{"error":"Invalid request, unsupported operation or already running"}','application/json')
            except Exception: return self.reply(503,b'{"error":"Operation unavailable"}','application/json')
        def do_GET(self):
            if self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}': return self.reply(403,b'Forbidden','text/plain')
            u=urlsplit(self.path)
            if u.path.startswith(f'/{token}/api/dashboard/'):
                from .dashboard import read, VIEWS
                view=u.path.rsplit('/',1)[1]
                try:
                    q=parse_qs(u.query,strict_parsing=True)
                    if view not in VIEWS or (view=='cgroup' and (set(q)!={'pid'} or len(q['pid'])!=1)) or (view!='cgroup' and q): raise ValueError()
                    pid=int(q['pid'][0]) if view=='cgroup' else None
                    if pid is not None and not 1<=pid<=4194304: raise ValueError()
                except ValueError: return self.reply(400,b'{"error":"Invalid diagnostic parameters"}','application/json')
                try:
                    with session_factory(state) as session: result=read(session.call,view,pid,cache=telemetry)
                    return self.reply(200,json.dumps(result).encode(),'application/json')
                except Exception: return self.reply(503,b'{"error":"Diagnostic unavailable"}','application/json')
            if u.path==f'/{token}/api/service' and not u.query:
                try:
                    from .worker import request
                    return self.reply(200,json.dumps(request('status')).encode(),'application/json')
                except Exception: return self.reply(503,b'{"error":"System service unavailable"}','application/json')
            if u.path==f'/{token}/api/autotune':
                try:
                    q=parse_qs(u.query,strict_parsing=True)
                    if not {'profile','reserve'}<=set(q) or set(q)-{'profile','reserve','pid'} or any(len(v)!=1 for v in q.values()): raise ValueError()
                    profile=q['profile'][0]; reserve=int(q['reserve'][0]); pid=int(q['pid'][0]) if 'pid' in q else None
                    if profile not in ('ai','desktop','server','embedded') or not 5<=reserve<=80 or (pid is not None and not 2<=pid<=4194304): raise ValueError()
                except (ValueError,KeyError): return self.reply(400,b'{"error":"Invalid parameters"}','application/json')
                try:
                    samples=[r['data']['sample'] for r in operator.status()['events'] if r['type']=='auto.decision']
                    with session_factory(state) as session:
                        ranking=session.call('benchmark/rank',{'samples':samples,'reserve':reserve})['result']
                        tuned=session.call('policy/autotune',{'rankings':ranking['ranking'],'reserve':reserve,'profile':profile})['result']
                        cfg=tuned['policy']; sample=session.call('memory/observe',{})['result']
                        opts=dict(reserve=reserve,low=cfg['low'],high=cfg['high'],hysteresis=cfg['hysteresis'],psi_max=cfg['psi_full_max'])
                        decision=session.call('policy/decide',{'sample':sample,'policy':opts})['result']
                        plan=session.call('policy/react',{'sample':sample,'decision':decision,'pids':[pid] if pid else [],'reserve':reserve,'hysteresis':cfg['hysteresis'],'batch_max_mib':cfg['batch_max_mib'],'psi_max':cfg['psi_full_max']})['result']
                    result=dict(autotune=tuned,benchmark=ranking,observation=sample,decision=decision,reclaim_plan=plan,apply=False)
                    return self.reply(200,json.dumps(result).encode(),'application/json')
                except Exception: return self.reply(503,b'{"error":"Autotune unavailable"}','application/json')
            if u.path==f'/{token}/api/benchmark' and not u.query:
                try:
                    samples=[r['data']['sample'] for r in operator.status()['events'] if r['type']=='auto.decision']
                    with session_factory(state) as session: result=session.call('benchmark/rank',{'samples':samples})['result']
                    return self.reply(200,json.dumps(result).encode(),'application/json')
                except Exception: return self.reply(503,b'{"error":"Benchmark unavailable"}','application/json')
            if u.path==f'/{token}/api/workloads' and not u.query:
                try:
                    with session_factory(state) as session: result=session.call('workload/inventory',{})['result']
                    return self.reply(200,json.dumps(result).encode(),'application/json')
                except Exception: return self.reply(503,b'{"error":"Workload inventory unavailable"}','application/json')
            if u.path==f'/{token}/api/diagnostics' and not u.query:
                from .diagnostics import summarize
                return self.reply(200,json.dumps(summarize(operator.status()['events'])).encode(),'application/json')
            if u.path==f'/{token}/api/auto' and not u.query:
                return self.reply(200,json.dumps(operator.status()).encode(),'application/json')
            if u.path==f'/{token}/':
                nonce=secrets.token_urlsafe(18); return self.reply(200,PAGE.replace('NONCE',nonce).encode(),'text/html; charset=utf-8',nonce)
            if u.path in (f'/{token}/api/observe',f'/{token}/api/top'):
                if u.query: return self.reply(400,b'{"error":"Unexpected parameters"}','application/json')
                try:
                    name='memory/observe' if u.path.endswith('/observe') else 'swap/top'
                    with session_factory(state) as session: result=session.call(name,{})['result']
                    return self.reply(200,json.dumps(result).encode(),'application/json')
                except Exception: return self.reply(503,b'{"error":"Metrics unavailable"}','application/json')
            if u.path!=f'/{token}/api/recommend': return self.reply(404,b'Not found','text/plain')
            try:
                q=parse_qs(u.query,strict_parsing=True); valid = set(q)=={'profile','reserve'} and all(len(v)==1 for v in q.values())
                profile=q['profile'][0]; reserve=int(q['reserve'][0]); valid = valid and profile in ('ai','desktop','server','embedded') and 5<=reserve<=80
                if not valid: raise ValueError('invalid parameters')
            except (ValueError,AssertionError,KeyError): return self.reply(400,b'{"error":"Invalid parameters"}','application/json')
            try:
                with session_factory(state) as s: result=s.call('setup/recommend',{'profile':profile,'reserve':reserve})['result']
                data=json.dumps(result).encode()
            except Exception as e:
                data=json.dumps({'error':f'URI Bus: {type(e).__name__}: {e}'}).encode(); return self.reply(503,data,'application/json')
            self.reply(200,data,'application/json')
    class Server(HTTPServer):
        def server_close(self):
            operator.stop()
            super().server_close()
    server=Server(('127.0.0.1',port),Handler)
    return server,f'http://127.0.0.1:{server.server_port}/{token}/'

def main(argv):
    p=argparse.ArgumentParser(description='Local browser configurator'); p.add_argument('--port',type=int,default=0); p.add_argument('--no-open',action='store_true'); p.add_argument('--uri-state',default='.fixswap-uribus'); a=p.parse_args(argv)
    import os
    if os.geteuid()==0: p.error('run web server as ordinary user')
    if not 0<=a.port<=65535: p.error('invalid port')
    try: server,url=create_server(a.port,a.uri_state)
    except OSError as e: p.exit(1,f'Cannot bind: {e}\n')
    with server:
        print(url,flush=True)
        if not a.no_open: threading.Thread(target=webbrowser.open,args=(url,),daemon=True).start()
        try: server.serve_forever()
        except KeyboardInterrupt: pass
