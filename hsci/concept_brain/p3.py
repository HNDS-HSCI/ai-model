"""P3: neural ranking of typed executable concepts, followed by exact verification."""
import json, random
from functools import lru_cache
import torch
from torch import nn
from torch.nn import functional as F

LEAVES=('x','y'); UNARY=('sq','abs'); BINARY=('add','sub','mul')
ARITY={**{x:0 for x in LEAVES},**{x:1 for x in UNARY},**{x:2 for x in BINARY}}
HELD={('sq','add'),('sq','sub'),('abs','mul'),('add','mul'),('sub','sq'),('mul','add')}

def validate(p):
    if not isinstance(p,tuple) or not p or p[0] not in ARITY or len(p)!=ARITY[p[0]]+1: raise ValueError('invalid typed program')
    for child in p[1:]: validate(child)
    return p

def execute(p,x,y):
    validate(p)
    def run(t):
        op=t[0]
        if op=='x': return x
        if op=='y': return y
        a=run(t[1])
        if op=='sq': return a*a
        if op=='abs': return abs(a)
        b=run(t[2])
        return a+b if op=='add' else a-b if op=='sub' else a*b
    return run(p)

@lru_cache(None)
def programs():
    leaves=[(x,) for x in LEAVES]
    d1=[(u,a) for u in UNARY for a in leaves]+[(o,a,b) for o in BINARY for a in leaves for b in leaves]
    d2=[(u,a) for u in UNARY for a in d1]+[(o,a,b) for o in BINARY for a in d1 for b in leaves]+[(o,a,b) for o in BINARY for a in leaves for b in d1]
    return tuple(leaves+d1+d2)

def split():
    eligible = tuple(p for p in programs() if len(p)>1)
    def held(p): return ARITY[p[1][0]]>0 and (p[0],p[1][0]) in HELD
    return tuple(p for p in eligible if not held(p)), tuple(p for p in eligible if held(p))

def tokens(p): return (p[0],)+sum((tokens(c) for c in p[1:]),())

class Inducer(nn.Module):
    def __init__(self,w=64):
        super().__init__(); self.names=tuple(ARITY); self.emb=nn.Embedding(len(self.names),w); self.rnn=nn.GRU(w,w,batch_first=True)
        self.obs=nn.Sequential(nn.Linear(3,w),nn.GELU(),nn.Linear(w,w)); self.out=nn.Sequential(nn.Linear(w,w),nn.GELU(),nn.Linear(w,w))
    def program_vectors(self,ps):
        seq=[torch.tensor([self.names.index(t) for t in tokens(p)]) for p in ps]
        lens=torch.tensor([len(s) for s in seq]); pad=nn.utils.rnn.pad_sequence(seq,batch_first=True)
        z,_=self.rnn(self.emb(pad)); return F.normalize(z[torch.arange(len(ps)),lens-1],dim=-1)
    def episode_vectors(self,s): return F.normalize(self.out(self.obs(s).mean(1)),dim=-1)
    def scores(self,s,ps): return self.episode_vectors(s)@self.program_vectors(ps).T

def episode(p,rng,n=8,limit=4):
    pairs=rng.sample([(x,y) for x in range(-limit,limit+1) for y in range(-limit,limit+1)],n+1)
    return [(x,y,execute(p,x,y)) for x,y in pairs[:-1]],pairs[-1]

def tensor_support(rows): return torch.tensor(rows,dtype=torch.float32)/torch.tensor([4.,4.,256.])

def verify(s,p): return all(execute(p,x,y)==z for x,y,z in s)

def infer(s,q,ps,order,k=None):
    """Only verified definitions may answer; conflicting outputs cause abstention."""
    checked=order if k is None else order[:k]; valid=[ps[i] for i in checked if verify(s,ps[i])]
    outputs={execute(p,*q) for p in valid}
    return {'checked':len(checked),'verified':len(valid),'answer':next(iter(outputs)) if len(outputs)==1 else None,'ambiguous':len(outputs)>1,'scope_complete':set(checked)==set(range(len(ps)))}

def train(seed=7,steps=600,batch=64):
    torch.manual_seed(seed); torch.set_num_threads(1); rng=random.Random(seed); train_ps,_=split(); m=Inducer(); opt=torch.optim.Adam(m.parameters(),lr=.002)
    for _ in range(steps):
        ps=rng.sample(train_ps,min(batch,len(train_ps))); s=torch.stack([tensor_support(episode(p,rng)[0]) for p in ps]); logits=m.scores(s,ps)*12
        loss=F.cross_entropy(logits,torch.arange(len(ps))); opt.zero_grad(); loss.backward(); opt.step()
    return m

@torch.no_grad()
def evaluate(m,seed=107,n=200,k=16):
    rng=random.Random(seed); train_ps,test_ps=split(); pool=programs(); pv=m.program_vectors(pool); results={}
    for name,group in [('seen',train_ps),('held_compositions',test_ps)]:
        stats={key:{'correct':0,'answered':0,'ambiguous':0,'checked':0,'target_recall':0} for key in ('neural','random','exhaustive')}
        for _ in range(n):
            target=rng.choice(group); s,q=episode(target,rng); truth=execute(target,*q); scores=(m.episode_vectors(tensor_support([s]))@pv.T).squeeze(0); neural=scores.argsort(descending=True).tolist(); rand=list(range(len(pool))); rng.shuffle(rand)
            for key,order,budget in [('neural',neural,k),('random',rand,k),('exhaustive',list(range(len(pool))),None)]:
                r=infer(s,q,pool,order,budget); t=stats[key]; t['correct']+=int(r['answer']==truth); t['answered']+=int(r['answer'] is not None); t['ambiguous']+=int(r['ambiguous']); t['checked']+=r['checked']; t['target_recall']+=int(pool.index(target) in (order if budget is None else order[:budget]))
        results[name]={key:{**v,'episodes':n} for key,v in stats.items()}
    return results

if __name__=='__main__':
    print(json.dumps({'pool':len(programs()),'split':[len(x) for x in split()],'results':{str(s):evaluate(train(s),seed=s+100) for s in (7,11,19)}},sort_keys=True))
