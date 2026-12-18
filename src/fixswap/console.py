"""Read-only console. Mutating DSL intents produce plans, never execute."""
from .interface import parse_dsl, translate
from .bus import PREFIX
READ={'memory.status':'memory/status','swap.top':'swap/top','setup.recommend':'setup/recommend'}
URI_READ={'protection/status','workload/services','memory/status','memory/observe','swap/top','setup/inventory'}
def execute(data, session):
    if not isinstance(data,dict) or set(data)!={'mode','text'}: raise ValueError('invalid request')
    mode,text=data['mode'],data['text']
    if not isinstance(text,str) or not 0<len(text)<=512: raise ValueError('invalid text')
    if mode=='uri':
        if not text.startswith(PREFIX) or text[len(PREFIX):] not in URI_READ: raise ValueError('URI not allowed')
        name=text[len(PREFIX):]; params={}
    elif mode in ('nl','dsl'):
        op,params=parse_dsl(translate(text) if mode=='nl' else text)
        if op not in READ: return {'mode':'plan','operation':op,'parameters':params,'apply':False}
        name=READ[op]
    else: raise ValueError('unknown mode')
    return {'mode':'query','uri':PREFIX+name,'result':session.call(name,params)['result']}
