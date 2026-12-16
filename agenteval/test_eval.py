import json, unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from app import app
from engine import *

class Checks(unittest.TestCase):
    def test_paired(self):
        from benchmark import paired,guard_replay
        d=paired()
        assert (d['left']['hit'],d['right']['hit'],guard_replay())==(36,31,34)
        for s in [d['left'],d['right']]:
            assert s['p95']==sorted(x['ms'] for x in s['rows'])[34]
            assert 0<=s['cached']<=s['tin'] and s['cost']>0

    def test_fixture(self):
        cs=sample(546)
        assert len({c['id'] for c in cs})==546
        assert all(c['expected'] in LABELS for c in cs)
        assert len({c['id'] for c in sample(540)})==540
        assert all('expected' not in blind(c) for c in cs)

    def test_baseline(self):
        d=offline()
        assert d['changes']=={'修复':90,'退化':0,'均错':0,'均对':456}
        assert d['left']['tokens'] is None

    def test_pilot(self):
        d=pilot()
        assert (d['left']['hit'],d['right']['hit'])==(14,18)
        assert d['left']['rows'][0]['original']=='新客户跟进'
        assert d['right']['p95'] is None
        assert d['left']['rows'][11]['predicted']=='补问'
        with self.assertRaises(ValueError):compare(d['left'],offline()['right'])

    def test_model(self):
        def respond(request):
            body=json.loads(request.content)
            assert 'expected' not in body['prompt']
            if body['model']=='review':text='{"ok":false,"reason":"测试"}'
            else:text='{"label":"跟进"}'
            return httpx.Response(200,json=dict(response=text,prompt_eval_count=8,eval_count=4))
        with httpx.Client(base_url='http://test',transport=httpx.MockTransport(respond)) as client:
            r=report(sample(3),'test',judge='review',client=client)
            assert r['tokens']==36 and r['hit']==3 and '存疑' in r['rows'][0]['review']

    def test_model_error(self):
        with httpx.Client(base_url='http://test',transport=httpx.MockTransport(lambda req:httpx.Response(429))) as client:
            r=report(sample(1),'test',client=client)
            assert r['hit']==0 and r['rows'][0]['error']=='HTTPStatusError'

    def test_bounds(self):
        c=TestClient(app)
        assert c.post('/api/run',json={'n':547}).status_code==422
        assert c.post('/api/run',json={'kind':'models','a':'unknown'}).status_code==422
        assert c.get('/api/history/missing').status_code==404

if __name__=='__main__':unittest.main()
