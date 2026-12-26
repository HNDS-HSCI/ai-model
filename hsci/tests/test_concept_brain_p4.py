import json
import pytest
from hsci.concept_brain.p3 import execute, programs, split
from hsci.concept_brain.p4 import VersionSpace, ConceptRegistry, evaluate, input_grid

def test_partition_and_active_choice():
    ps=(('x',),('y',),('add',('x',),('y',))
    ps=(('x',),('y',),('add',('x',),('y',)) if False else (('x',),('y',),('add',('x',),('y',)),('mul',('x',),('y',)))
    s=VersionSpace(ps,input_grid(2))
    q=s.choose('active',__import__('random').Random(7))
    counts=s.partition(q)
    assert sum(counts.values())==4
    assert sum(v*v for v in counts.values())==min(sum(v*v for v in s.partition(q).values()) for q in s.domain)
    s.observe(q,execute(ps[2],*q))
    assert 2 in s.remaining

def test_equivalence_and_outside_domain():
    ps=(('add',('x',),('y',)),('add',('y',),('x',)),('sub',('x',),('y',)))
    s=VersionSpace(ps,input_grid(2)).teach(lambda x,y:x+y,9)
    assert s.resolved() and len(s.remaining)==2
    assert s.predict((5,7))==12
    a=VersionSpace((('x',),('y',)),input_grid(2))
    a.observe((1,1),1)
    assert a.predict((3,4)) is None
    assert a.predict((3,3))==3
    a.observe((1,2),99)
    assert not a.remaining and a.predict((1,1)) is None
    with pytest.raises(ValueError): a.observe((1,2),1)

def test_registry_roundtrip_and_tamper(tmp_path):
    ps=(('x',),('abs',('x',)))
    s=VersionSpace(ps,input_grid(2)).teach(lambda x,y:abs(x),4)
    reg=ConceptRegistry(); reg.promote('absolute_x',s)
    path=tmp_path/'concepts.json'; reg.save(path)
    loaded=ConceptRegistry.load(path)
    assert loaded.predict('absolute_x',(-8,0))==8
    data=json.loads(path.read_text()); data['payload']['records']['absolute_x']['signature'][0]=999
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError): ConceptRegistry.load(path)

def test_budget_zero_and_random_reproducibility():
    a=VersionSpace((('x',),('y',)),input_grid(2)).teach(lambda x,y:x,0)
    assert not a.observed and a.predict((1,2)) is None
    b=VersionSpace((('x',),('y',)),input_grid(2)).teach(lambda x,y:x,2,'random',7)
    c=VersionSpace((('x',),('y',)),input_grid(2)).teach(lambda x,y:x,2,'random',7)
    assert b.observed==c.observed
    with pytest.raises(ValueError): VersionSpace().choose('other',__import__('random').Random())

def test_held_out_evaluation_is_disjoint():
    a,b=split(); assert not set(a)&set(b)
    r=evaluate(seed=7,budget=1,limit=2)
    assert r['held_compositions']['active']['episodes']==len(b)
    assert r['seen']['active']['episodes']==len(a)
    for group in r.values():
        for metrics in group.values():
            assert metrics['correct_queries']<=metrics['answered_queries']
            assert metrics['queries']<=metrics['episodes']
