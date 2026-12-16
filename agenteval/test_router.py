import asyncio,os,unittest
from router import Gateway,Inquiry,key_for
from router_eval import CASES,blind,measure,exercise

class Routing(unittest.IsolatedAsyncioTestCase):
    async def test_replay(self):
        d=await measure()
        self.assertEqual((d['hit'],d['cold']['calls'],d['warmCalls']),(36,26,0))
        self.assertEqual(len(d['checks']),6)

    async def test_timeout(self):
        async def stalled(*a):await asyncio.sleep(.1)
        g=Gateway(stalled,timeout=.005)
        q=Inquiry(**blind(CASES[0]))
        result=await g.classify(q)
        self.assertEqual(result['route'],'manual')
        self.assertEqual(g.metrics['calls'],3)
        self.assertFalse(g.cache)

    async def test_no_retry_auth(self):
        self.assertEqual((await exercise(['fatal']))['route'],'manual')

    async def test_context(self):
        p=blind(CASES[0])
        self.assertNotEqual(key_for(p),key_for(p|dict(history=[p['row']])))

    async def test_redis_down(self):
        class Down:
            async def get(self,*a):raise ConnectionError()
            async def set(self,*a,**kw):raise ConnectionError()
        async def stub(*a):return '跟进'
        g=Gateway(stub,redis=Down())
        q=Inquiry(**blind(CASES[0]))
        await g.classify(q)
        self.assertEqual((await g.classify(q))['route'],'memory')
        self.assertEqual(g.metrics['redis_errors'],3)

    @unittest.skipUnless(os.getenv('TEST_REDIS_URL'),'requires isolated Redis')
    async def test_shared(self):
        from redis.asyncio import from_url
        db=from_url(os.environ['TEST_REDIS_URL'],decode_responses=True)
        async def stub(*a):return '跟进'
        q=Inquiry(**blind(CASES[0]))
        try:
            self.assertEqual((await Gateway(stub,redis=db).classify(q))['route'],'primary')
            self.assertEqual((await Gateway(stub,redis=db).classify(q))['route'],'redis')
        finally:await db.aclose()
