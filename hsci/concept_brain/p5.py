"""P5: amortized neural ranking of finite version-space partitions."""
import random
import torch
from torch import nn
from .p4 import VersionSpace, input_grid
from .p3 import programs, split, execute

class QueryPolicy(nn.Module):
    def __init__(self,width=64):
        super().__init__()
        self.element=nn.Sequential(nn.Linear(1,width),nn.GELU(),nn.Linear(width,width))
        self.score=nn.Sequential(nn.Linear(width+1,width),nn.GELU(),nn.Linear(width,1))
    def forward(self,features):
        z=self.element(features.unsqueeze(-1)).mean(1)
        return self.score(torch.cat((z,features.max(1).values[:,None]),1)).squeeze(1)

def features(space):
    qs=[q for q in space.domain if q not in space.observed]
    if not qs: return qs,torch.empty(0,0)
    counts=[list(space.partition(q).values()) for q in qs]
    width=max(map(len,counts)); n=max(1,len(space.remaining))
    return qs,torch.tensor([sorted(c,reverse=True)+[0]*(width-len(c)) for c in counts],dtype=torch.float32)/n

def scores(space):
    qs,f=features(space)
    return qs,(f*f).sum(1)

def choose(space,policy):
    qs,f=features(space)
    if not qs: return None
    with torch.no_grad(): return qs[int(policy(f).argmin())]

def train(seed=7,steps=500):
    torch.manual_seed(seed); torch.set_num_threads(1); rng=random.Random(seed)
    model=QueryPolicy(); opt=torch.optim.Adam(model.parameters(),lr=.001)
    train_ps,_=split(); pool=programs(); domain=input_grid()
    for _ in range(steps):
        target=rng.choice(train_ps); s=VersionSpace(pool,domain)
        for q in rng.sample(domain,rng.randrange(4)): s.observe(q,execute(target,*q))
        qs,f=features(s)
        if not qs or not s.remaining: continue
        truth=(f*f).sum(1); diff=truth[:,None]-truth[None,:]; mask=diff>1e-8
        if not mask.any(): continue
        pred=model(f); pd=pred[:,None]-pred[None,:]
        loss=nn.functional.softplus(-pd[mask]).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    return model

def evaluate(model,seed=107,budget=2,limit=4):
    rng=random.Random(seed); pool=programs(); domain=input_grid(limit); seen,held=split()
    missing=(('sq',('sq',('sq',('x',)))),('add',('sq',('sq',('x',))),('sq',('sq',('y',)))),('abs',('sub',('sq',('x',)),('sq',('y',)))))
    results={}
    for group,targets in [('seen',seen),('held',held),('missing',missing)]:
        rows={k:{'episodes':0,'resolved':0,'empty':0,'answered':0,'correct':0,'unobserved':0,'regret_sum':0.,'decisions':0} for k in ('random','active','neural')}
        for target in targets:
            for k,t in rows.items():
                s=VersionSpace(pool,domain); teacher=lambda x,y:execute(target,x,y)
                for _ in range(budget):
                    if s.resolved() or not s.remaining: break
                    qs,truth=scores(s)
                    if k=='random': q=rng.choice(qs)
                    elif k=='active': q=qs[int(truth.argmin())]
                    else: q=choose(s,model)
                    j=qs.index(q); t['regret_sum']+=float(truth[j]-truth.min()); t['decisions']+=1
                    s.observe(q,teacher(*q))
                t['episodes']+=1; t['resolved']+=int(s.resolved()); t['empty']+=int(not s.remaining)
                for q in domain:
                    if q in s.observed: continue
                    t['unobserved']+=1; a=s.predict(q)
                    t['answered']+=int(a is not None); t['correct']+=int(a is not None and a==teacher(*q))
        results[group]=rows
    return results

if __name__=='__main__':
    import json
    print(json.dumps({str(seed):evaluate(train(seed),seed+100) for seed in (7,11,19)},indent=2))
