import pytest
from hsci.mind.concept_core import INT, Library
from hsci.mind.concept_memory import ConceptMemory

def test_restart_and_composition(tmp_path):
    path = str(tmp_path / 'concepts.db')
    lib = Library()
    store = ConceptMemory(path)
    result = store.learn(lib, 'square', [((2,), 4), ((3,), 9), ((4,), 16)], verification=[((7,), 49), ((11,), 121)], max_size=5)
    assert result.status == 'acquired'
    store.close()
    lib = Library()
    store = ConceptMemory(path)
    store.load(lib)
    assert lib.call('square', 25) == 625
    result = store.learn(lib, 'double', [((2,), 4), ((3,), 6), ((5,), 10)], verification=[((9,), 18)], max_size=5)
    assert result.status == 'acquired'
    store.close()
    lib = Library()
    store = ConceptMemory(path)
    store.load(lib)
    assert lib.call('square', lib.call('double', 5)) == 100
    assert lib.call('square', 25) == 625
    store.close()

def test_candidate_and_rejection_do_not_persist(tmp_path):
    lib = Library()
    store = ConceptMemory(str(tmp_path / 'concepts.db'))
    candidate = store.learn(lib, 'square', [((2,), 4), ((3,), 9)], max_size=5)
    assert candidate.status == 'candidate'
    assert 'square' not in lib.concepts
    rejected = store.acquire(lib, candidate.concept, [((4,), 999)])
    assert rejected.status == 'rejected'
    assert 'square' not in Library().concepts
    store.close()

def test_duplicate_names_rejected(tmp_path):
    lib = Library()
    store = ConceptMemory(str(tmp_path / 'concepts.db'))
    with pytest.raises(ValueError):
        store.learn(lib, 'add', [((2,), 4)], verification=[((3,), 6)])
    store.close()

def test_verification_must_be_independent(tmp_path):
    lib = Library()
    store = ConceptMemory(str(tmp_path / 'concepts.db'))
    with pytest.raises(ValueError, match='independent'):
        store.learn(lib, 'square', [((2,), 4), ((3,), 9)], verification=[((2,), 4)], max_size=5)
    assert 'square' not in lib.concepts
    store.close()

def test_told_set_survives_reload(tmp_path):
    lib = Library()
    store = ConceptMemory(str(tmp_path / 'concepts.db'))
    concept = lib.teach_set('vowel', ['a', 'e', 'i', 'o', 'u'])
    del lib.concepts['vowel']
    assert store.acquire(lib, concept, [(('y',), False)]).status == 'acquired'
    store.close()
    lib = Library()
    store = ConceptMemory(str(tmp_path / 'concepts.db'))
    store.load(lib)
    assert lib.call('vowel', 'a') is True
    assert lib.call('vowel', 'y') is False
    store.close()
