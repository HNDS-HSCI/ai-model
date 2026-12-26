"""P2 relational few-shot induction; CPU experiment, no pretrained weights."""
import json, math, random
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F

SCALE=512.
class RelationalInducer(nn.Module):
    def __init__(self, width=64):
        super().__init__()
        self.example=nn.Sequential(nn.Linear(3,width),nn.GELU(),nn.Linear(width,width))
        self.query=nn.Sequential(nn.Linear(2,width),nn.GELU(),nn.Linear(width,width))
        self.key=nn.Linear(width,width,bias=False)
        self.value=nn.Sequential(nn.Linear(2*width,width),nn.GELU(),nn.Linear(width,width))
        self.out=nn.Sequential(nn.Linear(2*width,width),nn.GELU(),nn.Linear(width,1))
    def predict(self,s,q):
        e=self.example(s); u=self.query(q)
        a=torch.softmax((self.key(e)*u[:,None]).sum(-1)/math.sqrt(e.shape[-1]),dim=1)
        v=self.value(torch.cat((e,u[:,None].expand_as(e)),dim=-1))
        z=(a[...,None]*v).sum(1)
        return self.out(torch.cat((z,u),dim=-1)).squeeze(-1)

def make_rule(rng, families):
    f=rng.choice(families)
    if f=='affine':
        a,b=rng.randint(-3,3),rng.randint(-3,3)
        if a==b==0: a=1
        return f,lambda x,y:a*x+b*y
    if f=='product': return f,lambda x,y:x*y
    if f=='square_sum': return f,lambda x,y:(x+y)**2
    if f=='square_diff': return f,lambda x,y:(x-y)**2
    raise ValueError(f)

def episode(rng,families,n,limit=12):
    f,fn=make_rule(rng,families)
    pairs=rng.sample([(x,y) for x in range(-limit,limit+1) for y in range(-limit,limit+1)],n+1)
    s,q=pairs[:-1],pairs[-1]
    return f,[[x/12,y/12,fn(x,y)/SCALE] for x,y in s],[v/12 for v in q],fn(*q)/SCALE

def batch(rng,families,b,n=5,limit=12):
    rows=[episode(rng,families,n,limit) for _ in range(b)]
    return (torch.tensor([r[1] for r in rows],dtype=torch.float32),torch.tensor([r[2] for r in rows],dtype=torch.float32),torch.tensor([r[3] for r in rows],dtype=torch.float32))

def train(seed=7,steps=200,b=128):
    torch.manual_seed(seed); torch.set_num_threads(1); rng=random.Random(seed)
    m=RelationalInducer(); opt=torch.optim.Adam(m.parameters(),lr=.001)
    for _ in range(steps):
        s,q,y=batch(rng,['affine','product'],b)
        loss=F.mse_loss(m.predict(s,q),y)
        opt.zero_grad();loss.backward();opt.step()
    return m

def candidates(y,rng,k=9):
    t=round(y*SCALE); vals=[t]
    while len(vals)<k:
        v=t+rng.choice([-1,1])*rng.randint(1,32) if len(vals)<5 else rng.randint(-512,512)
        if v not in vals: vals.append(v)
    rng.shuffle(vals)
    return torch.tensor(vals,dtype=torch.float32)/SCALE

@torch.no_grad()
def evaluate(m,seed=101,n=512,limit=12):
    rng=random.Random(seed); out={}
    for f in ['affine','product','square_sum','square_diff']:
        correct=0; err=0
        for _ in range(n):
            _,s,q,y=episode(rng,[f],5,limit)
            s=torch.tensor([s]);q=torch.tensor([q]); pred=m.predict(s,q).item()
            c=candidates(y,rng); correct+=int(c[(c-pred).abs().argmin()]==round(y*SCALE)/SCALE)
            err+=abs(pred-y)*SCALE
        out[f]={'correct':correct,'episodes':n,'accuracy':correct/n,'mae':err/n}
    return out

class Memory:
    """Persist actual support examples; embeddings are derived, not canonical."""
    def __init__(self): self.records={}
    def teach(self,name,support):
        if name in self.records: raise ValueError('duplicate concept')
        if not support or any(len(row)!=3 for row in support): raise ValueError('expected nonempty triples')
        if any(not math.isfinite(float(v)) for row in support for v in row): raise ValueError('nonfinite observation')
        self.records[name]=[list(map(float,row)) for row in support]
    def save(self,path): Path(path).write_text(json.dumps({'version':1,'records':self.records},sort_keys=True),encoding='utf8')
    @classmethod
    def load(cls,path):
        data=json.loads(Path(path).read_text(encoding='utf8'))
        if data['version']!=1: raise ValueError('unsupported version')
        m=cls()
        for name,s in data['records'].items(): m.teach(name,s)
        return m
    def predict(self,model,name,q):
        s=torch.tensor([self.records[name]],dtype=torch.float32); q=torch.tensor([q],dtype=torch.float32)
        with torch.no_grad(): return model.predict(s,q).item()

def ambiguity(support, hypotheses, query):
    """Return all exactly consistent candidate rules and their distinct query outputs."""
    consistent=[h for h in hypotheses if all(h(x,y)==z for x,y,z in support)]
    return sorted(set(h(*query) for h in consistent))

if __name__=='__main__':
    for seed in (7,11,19): print(json.dumps({'seed':seed,'metrics':evaluate(train(seed),seed=seed+100)},sort_keys=True))
