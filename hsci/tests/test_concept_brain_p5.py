import torch
from hsci.concept_brain.p3 import programs
from hsci.concept_brain.p4 import VersionSpace,input_grid
from hsci.concept_brain.p5 import QueryPolicy,features,scores,choose,train,evaluate

def test_features_permutation():
    a=VersionSpace(programs(),input_grid())
    b=VersionSpace(tuple(reversed(programs())),input_grid())
    assert torch.equal(features(a)[1],features(b)[1])

def test_oracle_and_neural_choice():
    import random
    s=VersionSpace(programs(),input_grid())
    qs,truth=scores(s)
    assert qs[int(truth.argmin())]==s.choose('active',random.Random(7))
    assert choose(s,QueryPolicy()) in qs

def test_missing_detection():
    r=evaluate(QueryPolicy(),budget=0,limit=1)
    assert r['missing']['neural']['resolved']==0

def test_reproducible_training():
    a=train(7,10); b=train(7,10)
    assert all(torch.equal(x,y) for x,y in zip(a.parameters(),b.parameters()))
