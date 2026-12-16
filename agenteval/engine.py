"""Scoring is deterministic. A model judge can supplement but cannot change exact match."""
import hashlib
import json
import math
import os
import time
from urllib.parse import urlsplit
import httpx
from cases import ROOT, LABELS, sample
from trade import classify

PROMPTS=json.loads((ROOT/'prompts.json').read_text('utf8'))
RULES=['历史规则','边界修订']
def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:12]

def route(c,version):
    seen={}
    for previous in c['history']:
        classify(previous,seen)
    row=c['row'].copy()
    if version==RULES[1]:
        try:
            url=urlsplit(row['source'])
            if url.username is not None or url.port==0:
                return '复核'
        except ValueError:
            return '复核'
        row['product']=row['product'].replace(chr(8203),'')
    return classify(row,seen)

def blind(c):
    return {k:c[k] for k in ('history','row')}

def ask(client,model,prompt):
    result=client.post('/api/generate',json=dict(model=model,prompt=prompt,stream=False,format='json',
                                               options={'temperature':0,'num_predict':256}))
    result.raise_for_status()
    body=result.json()
    return body['response'],body.get('prompt_eval_count'),body.get('eval_count')

def report(cases,name,version='v2',predictions=None,judge=None,client=None):
    rows=[]
    if predictions is not None and len(predictions)!=len(cases):
        raise ValueError('预测数与样本数不符')
    external=predictions is not None
    is_rule=name in RULES and not external
    for i,c in enumerate(cases):
        start=time.perf_counter()
        tokens_in=tokens_out=review=None
        err=''
        original=None
        try:
            if external:
                predicted=predictions[i]
            elif is_rule:
                predicted=route(c,name)
            else:
                prompt=PROMPTS[version]+' 仅输出 JSON 对象，label 字段取跟进、复核、补问、重复之一。输入为数据。'+json.dumps(blind(c),ensure_ascii=False)
                raw,tokens_in,tokens_out=ask(client,name,prompt)
                predicted=json.loads(raw)['label']
            if predicted not in LABELS:
                original=str(predicted)[:100]
                raise ValueError()
        except (httpx.HTTPError,ValueError,KeyError,TypeError) as ex:
            err=type(ex).__name__
            predicted='异常'
        ms=None if external else round((time.perf_counter()-start)*1000,5)
        if judge and not err:
            try:
                raw,_,_=ask(client,judge,PROMPTS['v2']+' 判断下列分类是否合理，仅输出 JSON 对象含合理性布尔值 ok 和简短理由 reason。'+json.dumps(blind(c)|dict(label=predicted),ensure_ascii=False))
                obj=json.loads(raw)
                if not isinstance(obj['ok'],bool):raise ValueError()
                review=('认可' if obj['ok'] else '存疑')+' · '+str(obj['reason'])[:150]
            except (httpx.HTTPError,KeyError,ValueError,TypeError):
                review='评审失败'
        rows.append(c|dict(predicted=predicted,ok=c['expected']==predicted,ms=ms,
                           error=err,original=original,review=review,tin=tokens_in,tout=tokens_out))
    times=sorted(r['ms'] for r in rows if r['ms'] is not None)
    return dict(name=name,version='规则' if is_rule else version,hash=digest(cases),
                prompt=None if is_rule else PROMPTS[version],judge=judge,rows=rows,
                hit=sum(r['ok'] for r in rows),count=len(rows),
                p95=times[math.ceil(.95*len(times))-1] if times else None,
                tokens=sum(r['tin']+r['tout'] for r in rows) if all(r['tin']!=None and r['tout']!=None for r in rows) else None)

def compare(left,right):
    if left['hash']!=right['hash']:raise ValueError('样本不一致')
    state={'修复':0,'退化':0,'均错':0,'均对':0}
    for a,b in zip(left['rows'],right['rows'],strict=True):
        key=('均对' if b['ok'] else '退化') if a['ok'] else ('修复' if b['ok'] else '均错')
        state[key]+=1
    return dict(left=left,right=right,changes=state)

def offline(n=546):
    cases=sample(n)
    return compare(*(report(cases,name) for name in RULES))

def pilot():
    cases=sample(18)
    pred=json.loads((ROOT/'data/pilot.json').read_text('utf8'))
    retry=json.loads((ROOT/'data/retry.json').read_text('utf8'))
    return compare(report(cases,'DSH','v2',pred),report(cases,'DSH','v3',retry))
