import pytest
from hsci.concept_brain.p3 import *

def test_grammar_and_execution():
    assert execute(('sq',('add',('x',),('y',))),3,4)==49
    assert len(programs())==len(set(programs()))
    with pytest.raises(ValueError): execute(('sq',('x',),('y',)),1,2)
    with pytest.raises(ValueError): execute(('unknown',),1,2)

def test_structural_split():
    a,b=split(); assert a and b and not set(a)&set(b)
    assert all(p in programs() for p in a+b)
    assert ('sq',('add',('x',),('y',))) in b

def test_verification_and_ambiguity():
    ps=[('x',),('y',)]; s=[(1,1,1)]; q=(2,3)
    assert infer(s,q,ps,[0,1])['ambiguous']
    assert infer([(1,2,1)],q,ps,[1])['answer'] is None
    r=infer([(1,2,1)],q,ps,[0]); assert r['answer']==2 and not r['scope_complete']
    assert infer([(1,2,1)],q,ps,[0,1])['scope_complete']

def test_reproducibility():
    a=train(7,steps=2,batch=4); b=train(7,steps=2,batch=4)
    assert torch.equal(a.program_vectors(programs()),b.program_vectors(programs()))
