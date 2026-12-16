"""Single-process inquiry gateway. No outbound traffic unless explicitly enabled."""
import asyncio, hashlib, json, os, time
from collections import Counter, OrderedDict, deque
from urllib.parse import urlsplit
import httpx
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from benchmark import PREFIX
from cases import LABELS

class Row(BaseModel):
    model_config=ConfigDict(extra='forbid',str_max_length=400)
    company:str
    domain:str
    source:str
    product:str
    qty:str

class Inquiry(BaseModel):
    model_config=ConfigDict(extra='forbid')
    history:list[Row]=Field(default_factory=list,max_length=5)
    row:Row

def key_for(payload):
    raw=json.dumps(payload,sort_keys=True,ensure_ascii=False)
    return 'mr:v1:'+hashlib.sha256((PREFIX+raw).encode()).hexdigest()

async def cloud(model,payload):
    async with httpx.AsyncClient(timeout=8) as client:
        r=await client.post('https://api.deepseek.com/chat/completions',
            headers={'Authorization':'Bearer '+os.environ['DEEPSEEK_API_KEY']},
            json=dict(model=model,temperature=0,thinking={'type':'disabled'},max_tokens=64,
                      response_format={'type':'json_object'},
                      messages=[dict(role='user',content=PREFIX+json.dumps(payload,ensure_ascii=False))]))
        if r.status_code==429:return '429'
        if r.status_code>=500:return '503'
        if r.status_code>=400:return 'fatal'
        try:return json.loads(r.json()['choices'][0]['message']['content'])['label']
        except (ValueError,KeyError,IndexError,TypeError):return 'invalid'

class Gateway:
    def __init__(self,send,*,redis=None,limit=60,slots=4,ttl=300,timeout=10):
        self.send,self.redis,self.limit,self.ttl,self.timeout=send,redis,limit,ttl,timeout
        self.queue=deque()
        self.pool=asyncio.Semaphore(slots)
        self.cache=OrderedDict()
        self.pending={}
        self.metrics=Counter()

    async def classify(self,query):
        now=time.monotonic()
        while self.queue and now-self.queue[0]>=1:self.queue.popleft()
        if len(self.queue)>=self.limit:
            self.metrics['limited']+=1
            raise HTTPException(429,'容量已满',headers={'Retry-After':'1'})
        self.queue.append(now)
        self.metrics['requests']+=1
        p=query.model_dump()
        row=p['row']
        try:
            u=urlsplit(row['source'])
            valid=(u.scheme=='https' and u.hostname and u.hostname==row['domain'].strip().lower()
                   and u.username is None and u.port!=0 and row['company'].strip())
        except ValueError:valid=False
        if not valid:
            self.metrics['guard']+=1
            return dict(label='复核',route='guard',trace=[])
        k=key_for(p)
        if k in self.pending:
            self.metrics['joined']+=1
            result=await asyncio.shield(self.pending[k])
            return result|dict(joined=True)
        task=asyncio.create_task(self._lookup(k,p))
        self.pending[k]=task
        task.add_done_callback(lambda t:self.pending.pop(k,None))
        return await asyncio.shield(task)

    async def _lookup(self,k,p):
        if self.redis:
            try:
                label=await self.redis.get(k)
                if label in LABELS:
                    self.metrics['redis']+=1
                    return dict(label=label,route='redis',trace=[])
            except Exception:self.metrics['redis_errors']+=1
        if k in self.cache:
            until,label=self.cache.pop(k)
            if until>time.monotonic():
                self.cache[k]=(until,label)
                self.metrics['memory']+=1
                return dict(label=label,route='memory',trace=[])
        result=await self._route(p)
        if result['route']=='primary':
            self.cache[k]=(time.monotonic()+self.ttl,result['label'])
            if len(self.cache)>1024:self.cache.popitem(last=False)
            if self.redis:
                try:await self.redis.set(k,result['label'],ex=self.ttl)
                except Exception:self.metrics['redis_errors']+=1
        return result

    async def _route(self,p):
        trace=[]
        for i,model in enumerate(['deepseek-flash','deepseek-flash','deepseek-v4-pro']):
            if i==1:
                if trace[0]['status'] not in ('timeout','503'):continue
                await asyncio.sleep(.05)
            async with self.pool:
                self.metrics['calls']+=1
                try:answer=await asyncio.wait_for(self.send(model,p),self.timeout)
                except (httpx.TimeoutException,TimeoutError):answer='timeout'
                except httpx.TransportError:answer='503'
            status='ok' if answer in LABELS else answer if answer in ('timeout','429','503','fatal') else 'invalid'
            trace.append(dict(model=model,status=status))
            if status=='ok':
                route='primary' if i<2 else 'backup'
                self.metrics[route]+=1
                return dict(label=answer,route=route,trace=trace)
            if status=='fatal':break
        self.metrics['manual']+=1
        return dict(label='复核',route='manual',trace=trace)

def attach(app):
    cache=None
    if os.getenv('REDIS_URL'):
        from redis.asyncio import from_url
        cache=from_url(os.environ['REDIS_URL'],decode_responses=True,socket_timeout=.3,
                       socket_connect_timeout=.3)
    gateway=Gateway(cloud,redis=cache)

    @app.get('/api/router/metrics')
    async def metrics():
        return dict(gateway.metrics)

    @app.post('/api/router/classify')
    async def classify(query:Inquiry):
        if os.getenv('ROUTER_LIVE')!='1' or not os.getenv('DEEPSEEK_API_KEY'):
            raise HTTPException(503,'在线路由未启用，请使用离线演示')
        return await gateway.classify(query)
