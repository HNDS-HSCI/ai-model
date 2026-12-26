"""P4: exact version-space active concept learning over the P3 grammar."""
import hashlib
import json
import random
from pathlib import Path
from functools import lru_cache
from .p3 import execute, programs, split, validate


def input_grid(limit=3):
    if limit < 1: raise ValueError("limit must be positive")
    return tuple((x,y) for x in range(-limit,limit+1) for y in range(-limit,limit+1))


@lru_cache(maxsize=8)
def _execution_table(pool,domain):
    return tuple(tuple(execute(p,*q) for q in domain) for p in pool)


class VersionSpace:
    """All grammar programs consistent with observed deterministic examples."""
    def __init__(self, pool=None, domain=None):
        self.pool=tuple(programs() if pool is None else pool)
        self.domain=tuple(input_grid() if domain is None else domain)
        if not self.pool or not self.domain or len(set(self.domain))!=len(self.domain):
            raise ValueError("nonempty pool and distinct inputs required")
        for p in self.pool: validate(p)
        self.table=_execution_table(self.pool,self.domain)
        self.remaining=list(range(len(self.pool)))
        self.observed={}

    def observe(self,q,y):
        if q not in self.domain: raise ValueError("input outside domain")
        if q in self.observed and self.observed[q]!=y: raise ValueError("conflicting observation")
        self.observed[q]=y
        j=self.domain.index(q)
        self.remaining=[i for i in self.remaining if self.table[i][j]==y]
        return len(self.remaining)

    def partition(self,q):
        j=self.domain.index(q); groups={}
        for i in self.remaining:
            v=self.table[i][j]; groups[v]=groups.get(v,0)+1
        return groups

    def choose(self,strategy,rng):
        available=[q for q in self.domain if q not in self.observed]
        if not available: return None
        if strategy=='random': return rng.choice(available)
        if strategy!='active': raise ValueError("unknown strategy")
        # Uniform prior over syntactic hypotheses; minimize expected survivors.
        return min(available,key=lambda q:sum(n*n for n in self.partition(q).values()))

    def outputs(self,q):
        if not self.remaining: return set()
        if q in self.domain:
            j=self.domain.index(q); return {self.table[i][j] for i in self.remaining}
        return {execute(self.pool[i],*q) for i in self.remaining}

    def resolved(self):
        return bool(self.remaining) and all(len(self.outputs(q))==1 for q in self.domain)

    def predict(self,q):
        values=self.outputs(q)
        return next(iter(values)) if len(values)==1 else None

    def teach(self,teacher,budget,strategy='active',seed=0,initial=()):
        if budget<0: raise ValueError("negative budget")
        rng=random.Random(seed)
        for q in initial: self.observe(q,teacher(*q))
        for _ in range(budget):
            if self.resolved() or not self.remaining: break
            q=self.choose(strategy,rng)
            if q is None: break
            self.observe(q,teacher(*q))
        return self


def evaluate(seed=7,budget=3,limit=3):
    rng=random.Random(seed); pool=programs(); domain=input_grid(limit)
    groups=split(); results={}
    for name,group in zip(('seen','held_compositions'),groups):
        rows={}
        for strategy in ('active','random'):
            totals={'episodes':0,'resolved':0,'correct_queries':0,'answered_queries':0,'queries':0,'survivors':0,'unobserved_queries':0}
            for target in group:
                # Each target once per strategy; independent fixed random stream.
                teacher=lambda x,y,p=target:execute(p,x,y)
                vs=VersionSpace(pool,domain).teach(teacher,budget,strategy,rng.randrange(2**32))
                totals['episodes']+=1; totals['resolved']+=int(vs.resolved())
                totals['queries']+=len(vs.observed); totals['survivors']+=len(vs.remaining)
                for q in domain:
                    if q in vs.observed: continue
                    totals['unobserved_queries']+=1
                    answer=vs.predict(q)
                    totals['answered_queries']+=int(answer is not None)
                    totals['correct_queries']+=int(answer is not None and answer==teacher(*q))
            rows[strategy]=totals
        results[name]=rows
    return results


class ConceptRegistry:
    """Persist all finite-domain equivalent definitions, not an arbitrary winner."""
    def __init__(self): self.records={}

    def promote(self,name,space):
        if not isinstance(name,str) or not name.strip() or name in self.records: raise ValueError("invalid or duplicate name")
        if not space.resolved(): raise ValueError("concept not identified on domain")
        self.records[name]={'domain':[list(q) for q in space.domain],
                            'definitions':[space.pool[i] for i in space.remaining],
                            'signature':[space.predict(q) for q in space.domain]}

    def predict(self,name,q):
        record=self.records[name]; values={execute(p,*q) for p in record['definitions']}
        return next(iter(values)) if len(values)==1 else None

    def save(self,path):
        payload={'version':1,'records':self.records}
        raw=json.dumps(payload,sort_keys=True,separators=(',',':'))
        envelope={'payload':payload,'sha256':hashlib.sha256(raw.encode()).hexdigest()}
        Path(path).write_text(json.dumps(envelope,sort_keys=True),encoding='utf-8')

    @classmethod
    def load(cls,path):
        envelope=json.loads(Path(path).read_text(encoding='utf-8')); payload=envelope['payload']
        raw=json.dumps(payload,sort_keys=True,separators=(',',':'))
        if hashlib.sha256(raw.encode()).hexdigest()!=envelope['sha256'] or payload['version']!=1: raise ValueError("invalid registry")
        reg=cls()
        def freeze(p): return tuple(freeze(x) if isinstance(x,list) else x for x in p)
        for name,r in payload['records'].items():
            domain=tuple(tuple(q) for q in r['domain']); defs=tuple(freeze(p) for p in r['definitions'])
            space=VersionSpace(defs,domain)
            if not space.resolved() or [space.predict(q) for q in domain]!=r['signature']: raise ValueError("inconsistent concept")
            reg.promote(name,space)
        return reg


if __name__=='__main__':
    print(json.dumps({str(b):evaluate(budget=b) for b in range(5)},sort_keys=True))
