"""Read-only explanations of policy decisions; no kernel writes."""
CATALOG = {
'MEM-001': ('info','RAM dostępny, SWAP zajęty','Sprawdź aktywność swap-in/out; nie odzyskuj zimnych stron bez potrzeby.'),
'MEM-002': ('warning','Niska rezerwa RAM','Wstrzymaj odzyskiwanie i ogranicz nowe zadania.'),
'MEM-003': ('critical','Krytyczny niedobór RAM','Wstrzymaj strojenie; ogranicz obciążenie.'),
'MEM-004': ('warning','Szybki spadek RAM','Wstrzymaj migrację.'),
'SWP-001': ('critical','Swap thrashing','Wstrzymaj migrację; sprawdź procesy i I/O.'),
'SWP-002': ('warning','SWAP bliski wyczerpania','Sprawdź zapotrzebowanie aplikacji.'),
'SWP-003': ('info','Brak SWAP','Sprawdź konfigurację sprzętową.'),
'PSI-001': ('warning','Presja pamięci','Wstrzymaj strojenie.'),
'PSI-002': ('warning','Presja I/O','Wstrzymaj migrację.'),
'CPU-001': ('warning','Presja CPU','Wstrzymaj kosztowne operacje.'),
'OOM-001': ('critical','Zdarzenie OOM','Sprawdź logi jądra i limity cgroups.'),
'CFG-001': ('warning','Konflikt konfiguracji','Sprawdź inne kontrolery.'),
'SYS-002': ('warning','Brak metryk','Pozostań w trybie diagnostycznym.'),
'SYS-004': ('info','Cooldown','Poczekaj na stabilizację.'),
'FBK-001': ('warning','Pogorszenie obserwowanych metryk','Wstrzymaj strojenie i sprawdź obciążenie.')}

def explain(decision):
    return [dict(id=k,severity=v[0],title=v[1],action=v[2]) for k in dict.fromkeys(decision.get('anomalies',[])) for v in [CATALOG.get(k,('info','Nieznana anomalia','Sprawdź dokumentację i logi.'))]]

def summarize(events):
    from collections import Counter
    decisions=[e['data'] for e in events if e['type']=='auto.decision']
    counts=Counter(k for d in decisions for k in set(d.get('anomalies',[])))
    latest=decisions[-1] if decisions else None
    return {'schema':'fixswap.diagnostics/v1','apply':False,'samples':len(decisions),'latest':latest,'active':explain(latest or {}),'counts':dict(counts),'errors':sum(e['type']=='auto.error' for e in events)}
