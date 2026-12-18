"""Deterministic NL/DSL adapter and OpenAPI contract; no shell evaluation."""
import argparse
import json
import re
import shlex
import sys
import unicodedata
from . import main as legacy

OPS = {'setup.recommend': ('setup', {'reserve': (5,80,20)}), 'swap.auto': ('auto', {'reserve': (5,80,20), 'interval': (1,3600,5)}), 'swap.reclaim': ('reclaim', {'pid': (2,4194304,0), 'reserve': (5,80,20), 'batch': (1,64,16), 'limit': (1,4096,256), 'interval': (1,3600,1)}), 'memory.status': ('status', {}), 'swap.top': ('top', {}),
       'swap.optimize': ('optimize', {'reserve': (5,80,20)}),
       'swap.watch': ('daemon', {'reserve': (5,80,20), 'interval': (1,3600,5)}),
       'swap.restore': ('restore', {'value': (0,200,60)})}

def parse_dsl(text):
    tokens = shlex.split(text)
    if not tokens or tokens[0] not in OPS: raise ValueError('Unknown operation')
    op = tokens[0]; params = {}; spec = OPS[op][1]
    for token in tokens[1:]:
        key, sep, val = token.partition('=')
        if not sep or key not in spec or key in params or not re.fullmatch(r'[0-9]+', val):
            raise ValueError('Invalid parameter: '+token)
        n = int(val); lo, hi, _ = spec[key]
        if not lo <= n <= hi: raise ValueError('Out of range: '+key)
        params[key] = n
    if op=='swap.reclaim' and 'pid' not in params: raise ValueError('Explicit pid required')
    return op, {k:params.get(k,v[2]) for k,v in spec.items()}

def translate(text):
    s = ''.join(c for c in unicodedata.normalize('NFKD', text.lower().replace('ł','l')) if not unicodedata.combining(c))
    s = re.sub(r'[?!.,]+$', '', s.strip())
    m = re.fullmatch(r'odzyskaj ram procesu (\d+)',s)
    if m: return 'swap.reclaim pid='+m[1]
    patterns = [
        (r'(dobierz ustawienia swap|optymalne ustawienia swap|recommend swap settings)', 'setup.recommend'),
        (r'(automatycznie optymalizuj pamiec|automatycznie zarzadzaj swap|auto optimize memory)', 'swap.auto'),
        (r'(pokaz stan pamieci|ile mam ram|status pamieci|show memory status)', 'memory.status'),
        (r'(co zajmuje swap|pokaz procesy w swap|show swap processes)', 'swap.top'),
        (r'(zoptymalizuj pamiec|preferuj ram|optimize memory)', 'swap.optimize reserve=20'),
        (r'(przywroc domyslne ustawienia|restore defaults)', 'swap.restore value=60')]
    for pattern, dsl in patterns:
        if re.fullmatch(pattern,s): return dsl
    m = re.fullmatch(r'(?:zostaw|zachowaj) (\d+)\s*% (?:wolnego|dostepnego) ram',s)
    if m: return 'swap.optimize reserve='+m[1]
    m = re.fullmatch(r'pilnuj pamieci co (\d+) sekund(?:y|e)?',s)
    if m: return 'swap.watch interval='+m[1]
    raise ValueError('Unknown NL intent; use explicit DSL')

def schema():
    paths = {}
    for op, (cmd, params) in OPS.items():
        props = {k:{'type':'integer','minimum':v[0],'maximum':v[1],**({'default':v[2]} if k!='pid' else {})} for k,v in params.items()}
        paths['/'+op.replace('.','/')] = {'post':{'operationId':op.replace('.','_'),'summary':op,'x-fixswap-dsl':op,'x-fixswap-local-only':True,'requestBody':{'content':{'application/json':{'schema':{'type':'object','properties':props,'additionalProperties':False, **({'required':['pid']} if op=='swap.reclaim' else {})}}}},'responses':{'200':{'description':'Local CLI result'}}}}
    return {'openapi':'3.0.3','info':{'title':'fixswap operation contract','version':'0.9.5'},'paths':paths}

def main(argv):
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['nl','dsl','schema']); p.add_argument('text',nargs='?'); p.add_argument('--apply',action='store_true'); p.add_argument('--plan',action='store_true'); a=p.parse_args(argv)
    if a.mode=='schema': print(json.dumps(schema(),indent=2)); return
    try:
        if not a.text: raise ValueError('Missing command')
        op, params = parse_dsl(translate(a.text) if a.mode=='nl' else a.text)
    except ValueError as e: p.error(str(e))
    args=[OPS[op][0]]
    for k,v in params.items(): args.extend(['--'+('original' if k=='value' else k),str(v)])
    if a.apply and op=="setup.recommend": p.error("setup is read-only")
    if a.apply: args.append('--apply')
    if a.plan: print(json.dumps({'operation':op,'parameters':params,'argv':args,'apply':a.apply})); return
    old=sys.argv
    try:
        sys.argv=['fixswap',*args]; legacy()
    finally: sys.argv=old
