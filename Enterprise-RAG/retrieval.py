from pathlib import Path
import re, sys, json
from collections import Counter
from math import log
here=Path(__file__).resolve().parent
def words(text):
    for word in re.findall('[一-鿿]+|[a-z0-9]+',text.lower()):
        if word[0]<'一':
            yield word
        else:
            for j in range(len(word)-1):
                yield word[j:j+2]

class BM25:
    def __init__(self,chunks):
        self.chunks=chunks
        self.tf=[Counter(words(c['text'])) for c in chunks]
        self.df=Counter(k for t in self.tf for k in t)
        self.mean=sum(t.total() for t in self.tf)/len(chunks)

    def search(self,q):
        terms=set(words(q))
        def score(t):
            length=1.2*(.25+.75*t.total()/self.mean)
            return sum(log((len(self.tf)+1)/(self.df[k]+.5))*2.2*t[k]/(t[k]+length)
                       for k in sorted(terms.intersection(t)))
        scored=[(score(t),c) for t,c in zip(self.tf,self.chunks)]
        return [c for s,c in sorted(scored,key=lambda x:-x[0]) if s>0]

import hashlib, time
import numpy as np
import onnxruntime as ort
sys.path.insert(0,str(here/'vendor'))
from tokenizers import Tokenizer

MODELS={
'bge-small-zh-v1.5':'15b717c382bcb518ba457b93ea6850ede7f4f1cd8937454aa06972366cd19bcc',
'bge-reranker-base':'dd98f3e67837d23210a6b7550c08cced4f61845b940ac45be3565840a10f3244'}
class Model:
    def __init__(self,name):
        root=here/'models'/name
        path=root/'model_quantized.onnx'
        if (root/'verified.onnx').exists():path=root/'verified.onnx'
        with path.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=MODELS[name]:
                raise ValueError('Unexpected model digest: '+name)
        self.tokenizer=Tokenizer.from_file(str(root/'tokenizer.json'))
        self.tokenizer.enable_truncation(max_length=512)
        pad='<pad>' if 'reranker' in name else '[PAD]'
        self.tokenizer.enable_padding(pad_id=self.tokenizer.token_to_id(pad),pad_token=pad)
        opts=ort.SessionOptions()
        opts.intra_op_num_threads=4
        opts.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(path),opts,providers=['CPUExecutionProvider'])
        self.names=[x.name for x in self.session.get_inputs()]
    def run(self,batch):
        data=self.tokenizer.encode_batch(batch)
        attrs={'input_ids':'ids','attention_mask':'attention_mask','token_type_ids':'type_ids'}
        feed={k:np.array([getattr(x,attrs[k]) for x in data],dtype=np.int64) for k in self.names}
        return self.session.run(None,feed)[0]
    def embed(self,texts):
        vec=np.vstack([self.run(texts[i:i+8])[:,0,:] for i in range(0,len(texts),8)])
        assert np.isfinite(vec).all() and np.all(np.linalg.norm(vec,axis=1)>0)
        return vec/np.linalg.norm(vec,axis=1,keepdims=True)

def fuse(a,b):
    scores={}
    for ranking in (a,b):
        for rank,i in enumerate(ranking,1):
            scores[i]=scores.get(i,0)+1/(60+rank)
    return sorted(scores,key=lambda i:(-scores[i],i))

class Search:
    def __init__(self,chunks):
        self.chunks=chunks
        self.index={c['id']:i for i,c in enumerate(chunks)}
        assert len(self.index)==len(chunks)

        self.bm=BM25(chunks)
        self.encoder=Model('bge-small-zh-v1.5')
        self.vectors=self.encoder.embed([c['text'] for c in chunks])
        self.reranker=None
    def retrieve(self,q):
        if not q.strip():raise ValueError('问题不能为空')
        ranks={
               'BM25':[self.index[c['id']] for c in self.bm.search(q)]}
        query=self.encoder.embed(['为这个句子生成表示以用于检索相关文章：'+q])[0]
        vector=np.argsort(-(self.vectors@query),kind='stable').tolist()
        ranks['向量']=vector
        ranks['混合']=fuse(ranks['BM25'],vector)
        return ranks
    def rerank(self,q,order):
        if self.reranker is None:self.reranker=Model('bge-reranker-base')
        pairs=[(q,self.chunks[i]['text']) for i in order[:8]]
        scores=np.concatenate([self.reranker.run(pairs[i:i+4]).reshape(-1) for i in range(0,len(pairs),4)])
        assert len(scores)==len(pairs) and np.isfinite(scores).all()
        return [order[j] for j in np.argsort(-scores,kind='stable')]+order[8:]
    def search(self,q,k=3):
        order=self.rerank(q,self.retrieve(q)['混合'])
        return [self.chunks[i] for i in order[:k]]


if __name__=='__main__':
    chunks=json.loads((here/'examples.json').read_text('utf8'))
    search=Search(chunks)
    for item in search.search(' '.join(sys.argv[1:]) or '仓库如何查看批次来源？'):
        print(item['id'],item['text'])
