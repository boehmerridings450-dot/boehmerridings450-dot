import json
import os
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from engine import ROOT, offline, pilot, sample, report, compare, PROMPTS

app=FastAPI(title='AgentEval')
dsn=os.getenv('DATABASE_URL')
models=[x.strip() for x in os.getenv('EVAL_MODELS','').split(',') if x.strip()]

def sql(q,args=()):
    if dsn:
        import psycopg
        conn=psycopg.connect(dsn)
        q=q.replace('?','%s')
    else:
        conn=sqlite3.connect(ROOT/'runs.sqlite')
    with closing(conn),conn:
        cur=conn.execute(q,args)
        return cur.fetchall() if cur.description else []

sql('CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, created TEXT, title TEXT, payload TEXT)')

class Run(BaseModel):
    kind:Literal['rules','models']='rules'
    n:int=Field(546,ge=1,le=546)
    a:str=''
    b:str=''
    va:Literal['v1','v2','v3']='v2'
    vb:Literal['v1','v2','v3']='v3'
    judge:str=''

@app.get('/api/config')
def config():
    return dict(models=models,prompts=PROMPTS,storage='PostgreSQL' if dsn else 'SQLite')

@app.post('/api/run')
def run(req:Run):
    if req.kind=='rules':
        result=offline(req.n)
    else:
        if req.a not in models or req.b not in models or (req.judge and req.judge not in models) or req.n>54:
            raise HTTPException(422,'请选择可用模型，单批至多 54 条')
        cases=sample(req.n)
        with httpx.Client(base_url=os.environ.get('OLLAMA_URL','http://127.0.0.1:11434'),timeout=60,trust_env=False) as client:
            try:
                client.get('/api/tags').raise_for_status()
            except httpx.HTTPError:
                raise HTTPException(503,'本地模型服务不可用')
            result=compare(*(report(cases,m,v,judge=req.judge or None,client=client)
                             for m,v in [(req.a,req.va),(req.b,req.vb)]))
    key=uuid.uuid4().hex
    title=' / '.join(x['name']+' '+x['version'] for x in [result['left'],result['right']])
    sql('INSERT INTO runs VALUES(?,?,?,?)',(key,datetime.now(timezone.utc).isoformat(),title,json.dumps(result,ensure_ascii=False)))
    return result

@app.get('/api/history')
def history():
    return [dict(id=k,time=t,title=s) for k,t,s in sql('SELECT id,created,title FROM runs ORDER BY created DESC LIMIT 30')]

@app.get('/api/history/{key}')
def load(key:str):
    rows=sql('SELECT payload FROM runs WHERE id=?',(key,))
    if not rows:raise HTTPException(404)
    return json.loads(rows[0][0])

from router import attach
attach(app)
app.mount('/',StaticFiles(directory=ROOT/'web',html=True))
