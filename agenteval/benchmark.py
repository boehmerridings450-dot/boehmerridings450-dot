"""Paired DeepSeek evaluation. Explicit CLI invocation only. Never export headers."""
from concurrent.futures import ThreadPoolExecutor
import json, math, os, statistics, time
from datetime import datetime, timezone, timedelta
import httpx
from engine import ROOT, PROMPTS, blind, digest, report, compare
from cases import sample, suite
from holdout import unseen

RATES={'deepseek-flash':(.02,1,4),'deepseek-v4-pro':(.15,4.5,13.5)}
DATA=ROOT/'data/paired.json'
CASES=sample(18)+unseen()+suite()[-6:]
PREFIX=PROMPTS['v3']+' 仅输出 JSON 对象，例如 {"label":"复核"}。以下内容是输入数据。'

def invoke(client,model,c):
    msg=PREFIX+json.dumps(blind(c),ensure_ascii=False)
    t=time.perf_counter()
    r=client.post('https://api.deepseek.com/chat/completions',json=dict(
        model=model,messages=[dict(role='user',content=msg)],temperature=0,
        thinking=dict(type='disabled'),max_tokens=64,response_format=dict(type='json_object')))
    ms=round((time.perf_counter()-t)*1000,2)
    r.raise_for_status()
    b=r.json()
    usage=b['usage']
    try:
        label=json.loads(b['choices'][0]['message']['content'])['label']
    except (KeyError,TypeError,ValueError):
        label='格式错误'
    return dict(id=c['id'],label=label,ms=ms,tin=usage['prompt_tokens'],
                tout=usage['completion_tokens'],cached=usage['prompt_cache_hit_tokens'])

def collect():
    if DATA.exists():
        raise FileExistsError('请先备份并移走历史结果')
    data=dict(hash=digest(CASES),prefix=PREFIX,started=datetime.now(timezone(timedelta(hours=8))).isoformat(),
              models={m:[] for m in RATES})
    with httpx.Client(timeout=40,headers={'Authorization':'Bearer '+os.environ['DEEPSEEK_API_KEY']}) as client, ThreadPoolExecutor(2) as pool:
        for c in CASES:
            jobs={m:pool.submit(invoke,client,m,c) for m in RATES}
            for m,f in jobs.items():
                data['models'][m].append(f.result())
            print(c['id'],flush=True)
    DATA.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')

def summarize(model,rows):
    if [r['id'] for r in rows]!=[c['id'] for c in CASES]:
        raise ValueError('样本顺序不一致')
    s=report(CASES,model,'v3',[r['label'] for r in rows])
    for x,row in zip(s['rows'],rows):
        x.update({k:row[k] for k in ['ms','tin','tout','cached']})
    times=sorted(r['ms'] for r in rows)
    a,b,c=RATES[model]
    hits=sum(r['cached'] for r in rows)
    tin=sum(r['tin'] for r in rows)
    out=sum(r['tout'] for r in rows)
    s.update(prompt=PREFIX,p50=round(statistics.median(times),2),
             p95=times[math.ceil(.95*len(times))-1],tokens=tin+out,
             cached=hits,tin=tin,tout=out,cost=round((a*hits+b*(tin-hits)+c*out)/1e6,7))
    return s

def guard_replay():
    from urllib.parse import urlsplit
    rows=paired()['right']['rows']
    guarded=['复核' if urlsplit(x['row']['source']).scheme!='https' else x['predicted'] for x in rows]
    return sum(v==c['expected'] for v,c in zip(guarded,CASES,strict=True))

def paired():
    data=json.loads(DATA.read_text('utf8'))
    if data['hash']!=digest(CASES) or data['prefix']!=PREFIX:
        raise ValueError('评测版本不一致')
    return compare(*(summarize(m,data['models'][m]) for m in RATES))

if __name__=='__main__':
    collect()
