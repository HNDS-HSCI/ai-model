"""P1: few-shot neural concept induction from raw numerical demonstrations.

Run: python -m hsci.concept_brain.p1 --epochs 200
A concept is an episode-specific set of input/output observations, not a fixed
class label. Candidate ranking is bounded; this is not arbitrary integer decoding.
"""
import argparse
import json
import random
from dataclasses import dataclass

import torch
from torch import nn
import torch.nn.functional as F


class ConceptInducer(nn.Module):
    """Encode demonstrations, then score query/candidate pairs against them."""
    def __init__(self, width=96, embedding=64):
        super().__init__()
        self.example = nn.Sequential(nn.Linear(3, width), nn.GELU(),
                                     nn.Linear(width, embedding))
        self.query = nn.Sequential(nn.Linear(2, width), nn.GELU(),
                                   nn.Linear(width, embedding))
        self.predictor = nn.Sequential(nn.Linear(2 * embedding, width), nn.GELU(),
                                       nn.Linear(width, 1))

    def encode(self, support):
        return self.example(support).mean(dim=1)

    def predict(self, support, query):
        z = self.encode(support)
        q = self.query(query)
        return self.predictor(torch.cat((z, q), dim=-1)).squeeze(-1)

    def forward(self, support, query, candidates):
        # Ranking is derived from the learned continuous prediction.
        pred = self.predict(support, query)
        return -(candidates - pred[:, None]).square()


@dataclass(frozen=True)
class Rule:
    family: str
    a: int = 0
    b: int = 0

    def __call__(self, x, y):
        if self.family == "affine": return self.a*x + self.b*y
        if self.family == "product": return x*y
        if self.family == "square_sum": return (x+y)**2
        if self.family == "square_diff": return (x-y)**2
        raise ValueError(self.family)


def rules(families):
    out = []
    if "affine" in families:
        out += [Rule("affine", a, b) for a in range(-3,4)
                for b in range(-3,4) if (a,b)!=(0,0)]
    out += [Rule(f) for f in ("product","square_sum","square_diff") if f in families]
    return out


def episode(rule, rng, support_size=5, scale=512.0, limit=12, k=9):
    """Raw triples only. Candidate distractors are generated without model access."""
    pairs = [(x,y) for x in range(-limit,limit+1)
             for y in range(-limit,limit+1)]
    rng.shuffle(pairs)
    s, q = pairs[:support_size], pairs[support_size]
    support = torch.tensor([[x/limit,y/limit,rule(x,y)/scale] for x,y in s],
                           dtype=torch.float32)
    truth = rule(*q)
    # Mix local and global distractors; do not force truth to the median.
    offsets = [d for d in range(-32,33) if d != 0]
    local = [truth+d for d in rng.sample(offsets, min(4,k-1))]
    choices = [truth] + local
    while len(choices) < k:
        v = rng.randint(-512,512)
        if v not in choices:
            choices.append(v)
    rng.shuffle(choices)
    return support, torch.tensor(q,dtype=torch.float32)/limit,         torch.tensor(choices,dtype=torch.float32)/scale, choices.index(truth)


def batch(rule_list, rng, n, **kwargs):
    rows = [episode(rng.choice(rule_list),rng,**kwargs) for _ in range(n)]
    return tuple(torch.stack([r[i] for r in rows]) for i in range(3)) + (
        torch.tensor([r[3] for r in rows]),)


def train(seed=7, epochs=200, batch_size=128, lr=0.001):
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    rng = random.Random(seed)
    model = ConceptInducer()
    opt = torch.optim.Adam(model.parameters(),lr=lr)
    train_rules = rules({"affine","product"})
    model.train()
    for _ in range(epochs):
        s,q,c,y = batch(train_rules,rng,batch_size)
        target = c.gather(1,y[:,None]).squeeze(1)
        loss = F.mse_loss(model.predict(s,q),target)
        opt.zero_grad()
        loss.backward()
        opt.step()
    return model


@torch.no_grad()
def evaluate(model, family, seed=101, n=512, **kwargs):
    rng = random.Random(seed)
    model.eval()
    s,q,c,y = batch(rules({family}),rng,n,**kwargs)
    scores = model(s,q,c)
    pred = scores.argmax(-1)
    truth = c.gather(1,y[:,None]).squeeze(1)
    mae = (model.predict(s,q)-truth).abs().mean().item()*512
    return {"family":family,"episodes":n,"correct":int((pred==y).sum()),
            "accuracy":float((pred==y).float().mean()),"mae":mae,"chance":1/c.shape[1]}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--epochs",type=int,default=200)
    parser.add_argument("--seed",type=int,default=7)
    args=parser.parse_args()
    model=train(args.seed,args.epochs)
    for i,family in enumerate(("affine","product","square_sum","square_diff")):
        print(json.dumps(evaluate(model,family,seed=101+i),sort_keys=True))


if __name__ == "__main__":
    main()
