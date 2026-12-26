"""Contract tests for the P1 neural concept experiment."""
import random
import torch
from hsci.concept_brain.p1 import ConceptInducer, Rule, batch, episode, evaluate, rules


def test_support_permutation_invariance():
    torch.manual_seed(3)
    model = ConceptInducer()
    s,q,c,_ = batch(rules({"affine"}),random.Random(4),8)
    assert torch.allclose(model(s,q,c),model(s.flip(1),q,c),atol=1e-6)


def test_episode_target_and_distractors():
    rng = random.Random(8)
    ranks = set()
    for _ in range(100):
        s,q,c,y = episode(Rule("product"),rng)
        assert len(set(c.tolist())) == 9
        assert s.shape == (5,3)
        ranks.add(int((c<c[y]).sum()))
    assert len(ranks) > 2  # target is not deterministically the median


def test_held_out_families_are_disjoint():
    train = set(rules({"affine","product"}))
    held = set(rules({"square_sum","square_diff"}))
    assert not train.intersection(held)


def test_evaluation_is_reproducible():
    torch.manual_seed(7)
    model = ConceptInducer()
    a = evaluate(model,"product",seed=101,n=16)
    b = evaluate(model,"product",seed=101,n=16)
    assert a == b
