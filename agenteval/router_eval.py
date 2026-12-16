"""Replay saved responses and simulate concurrent requests. No live inference."""
import asyncio,json
from benchmark import CASES,paired,blind
from router import Gateway,Inquiry,key_for
from cases import ROOT
from fastapi import HTTPException

async def exercise(events):
    stream=iter(events)
    async def send(model,p):
        status=next(stream)
        return '跟进' if status=='ok' else status
    return await Gateway(send).classify(Inquiry(**blind(CASES[0])))

async def measure():
    queries=[Inquiry(**blind(c)) for c in CASES]
    ref=paired()
    lookup={(s['name'],key_for(q.model_dump())):r['predicted']
            for s in (ref['left'],ref['right']) for r,q in zip(s['rows'],queries,strict=True)}
    async def recorded(m,p):return lookup[m,key_for(p)]
    gateway=Gateway(recorded,limit=100)
    cold=[await gateway.classify(q) for q in queries]
    first=dict(gateway.metrics)
    warm=[await gateway.classify(q) for q in queries]
    assert [x['label'] for x in cold]==[x['label'] for x in warm]
    hit=sum(x['label']==c['expected'] for x,c in zip(cold,CASES,strict=True))
    active=peak=0
    async def slow(m,p):
        nonlocal active,peak
        active+=1
        peak=max(peak,active)
        await asyncio.sleep(.02)
        active-=1
        return '跟进'
    burst=Gateway(slow,limit=120)
    await asyncio.gather(*(burst.classify(queries[0]) for _ in range(100)))
    limited=Gateway(slow,limit=40,slots=4)
    def unique(i):
        return queries[0].model_copy(update={'row':queries[0].row.model_copy(update={'qty':str(i+1)})})
    outcomes=await asyncio.gather(*(limited.classify(unique(i)) for i in range(100)),return_exceptions=True)
    assert sum(isinstance(x,HTTPException) and x.status_code==429 for x in outcomes)==60
    assert sum(isinstance(x,dict) for x in outcomes)==40 and peak==4
    assert burst.metrics['calls']==1 and burst.metrics['joined']==99
    checks=[]
    for f in json.loads((ROOT/'data/faults.json').read_text('utf8')):
        result=await exercise(f['events'])
        assert f['expect']==result['route'] and len(f['events'])==len(result['trace'])
        checks.append(f|result)
    return dict(n=len(queries),hit=hit,cold=first,warmCalls=gateway.metrics['calls']-first['calls'],
                burst=dict(burst.metrics),limited=dict(limited.metrics),peak=peak,checks=checks)

if __name__=='__main__':
    summary=asyncio.run(measure())
    print({k:v for k,v in summary.items() if k!='checks'})
    (ROOT/'web/router-data.js').write_text('window.routerReport='+json.dumps(summary,ensure_ascii=False),'utf8')
