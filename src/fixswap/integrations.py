"""Bounded local API diagnostics and explicitly authorized Ollama unload."""
import http.client
import json
import socket

class DockerConnection(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect('/var/run/docker.sock')

def request(conn, method, path, body=None):
    try:
        conn.request(method, path, body=json.dumps(body) if body is not None else None,
                     headers={'Content-Type':'application/json'})
        response=conn.getresponse()
        if not 200 <= response.status < 300: raise ValueError(f'HTTP {response.status}')
        raw=response.read(2*1024*1024+1)
        if len(raw)>2*1024*1024: raise ValueError('response exceeds limit')
        return json.loads(raw)
    finally: conn.close()

def ollama(method='GET', path='/api/ps', body=None):
    return request(http.client.HTTPConnection('127.0.0.1',11434,timeout=2),method,path,body)

def inventory():
    result={}
    for name,fn in [('ollama',lambda: ollama()),('docker',lambda: request(DockerConnection('localhost',timeout=2),'GET','/containers/json?limit=20'))]:
        try:
            data=fn()
            if name=='ollama':
                rows=[{k:m.get(k) for k in ('name','size','size_vram','expires_at')} for m in data['models'][:20]]
            else:
                rows=[{k:m.get(k) for k in ('Id','Names','State')} for m in data[:20]]
            result[name]={'status':'ok','items':rows}
        except (OSError,ValueError,KeyError,TypeError,http.client.HTTPException) as e:
            result[name]={'status':'unavailable','error':type(e).__name__}
    return result

def unload(model, *, apply=False, confirm=False):
    if not isinstance(model,str) or not 0<len(model)<=256 or any(ord(c)<32 for c in model): raise ValueError('invalid model')
    if not apply: return {'model':model,'apply':False,'operation':'unload','warning':'active requests may be affected'}
    if confirm is not True: raise ValueError('explicit confirmation required')
    if model not in [m.get('name') for m in ollama()['models']]: raise ValueError('model not loaded')
    ollama('POST','/api/generate',{'model':model,'keep_alive':0,'stream':False})
    return {'model':model,'apply':True,'still_loaded':model in [m.get('name') for m in ollama()['models']]}
