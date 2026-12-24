"""Persistent, verified concept acquisition for concept_core.Library."""
from __future__ import annotations
import json
import sqlite3
from dataclasses import dataclass
from typing import Any
from hsci.mind.concept_core import BOOL, INT, STR, Library, _names, type_of

_TYPES = {BOOL, INT, STR}

def _tree(value: Any, depth: int = 0) -> tuple:
    if depth > 100 or not isinstance(value, (list, tuple)) or not value:
        raise ValueError('invalid expression tree')
    tag = value[0]
    if tag == 'x' and len(value) == 2 and type(value[1]) is int and value[1] >= 0:
        return ('x', value[1])
    if tag == 'k' and len(value) == 2 and type(value[1]) in (int, bool, str):
        return ('k', value[1])
    if tag == 'ref' and len(value) == 2 and isinstance(value[1], str):
        return ('ref', value[1])
    if tag == 'member' and len(value) == 2 and isinstance(value[1], (list, tuple)):
        members = tuple(value[1])
        if not members or any(type(x) not in (int, bool, str) for x in members):
            raise ValueError('invalid members')
        if len({type_of(x) for x in members}) != 1:
            raise ValueError('mixed member types')
        return ('member', members)
    if tag == 'if' and len(value) == 4:
        return ('if', *(_tree(v, depth + 1) for v in value[1:]))
    if tag in ('call', 'rec'):
        if tag == 'call' and len(value) == 3 and isinstance(value[1], str) and isinstance(value[2], (list, tuple)):
            return ('call', value[1], tuple(_tree(v, depth + 1) for v in value[2]))
        if tag == 'rec' and len(value) == 2 and isinstance(value[1], (list, tuple)):
            return ('rec', tuple(_tree(v, depth + 1) for v in value[1]))
    raise ValueError('unsupported expression node')

def _validate(expr, args, ret, library):
    tag = expr[0]
    if tag == 'x':
        if expr[1] >= len(args):
            raise ValueError('argument index out of range')
        return args[expr[1]]
    if tag == 'k':
        return type_of(expr[1])
    if tag == 'ref':
        c = library.concepts[expr[1]]
        if c.args != (INT, INT) or c.ret != BOOL:
            raise ValueError('unsupported relation reference')
        return 'rel'
    if tag == 'member':
        if len(args) != 1 or type_of(expr[1][0]) != args[0]:
            raise ValueError('member type mismatch')
        return BOOL
    if tag == 'if':
        if _validate(expr[1], args, ret, library) != BOOL:
            raise ValueError('condition must be boolean')
        left = _validate(expr[2], args, ret, library)
        if left != _validate(expr[3], args, ret, library):
            raise ValueError('branch type mismatch')
        return left
    if tag == 'rec':
        if tuple(_validate(a, args, ret, library) for a in expr[1]) != args:
            raise ValueError('recursive argument mismatch')
        return ret
    c = library.concepts[expr[1]]
    if tuple(_validate(a, args, ret, library) for a in expr[2]) != c.args:
        raise ValueError('call argument mismatch')
    return c.ret

@dataclass(frozen=True)
class Acquisition:
    status: str
    concept: Any = None
    passed: int = 0
    total: int = 0

class ConceptMemory:
    """Single-writer durable store. Existing names are immutable in v1."""
    def __init__(self, path: str):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS concepts (
            name TEXT PRIMARY KEY, args TEXT NOT NULL, ret TEXT NOT NULL,
            body TEXT NOT NULL, kind TEXT NOT NULL, examples TEXT NOT NULL,
            checks TEXT NOT NULL, dependencies TEXT NOT NULL,
            schema_version INTEGER NOT NULL CHECK(schema_version = 1))""")
        self.db.commit()

    def close(self):
        self.db.close()

    def load(self, library: Library) -> Library:
        rows = self.db.execute('SELECT name,args,ret,body,kind,examples,checks,dependencies FROM concepts ORDER BY rowid').fetchall()
        for name, args, ret, body, kind, examples, checks, dependencies in rows:
            if name in library.concepts:
                raise ValueError(f'concept collision: {name}')
            args, body = tuple(json.loads(args)), _tree(json.loads(body))
            if set(_names(body)) != set(json.loads(dependencies)):
                raise ValueError('dependency mismatch')
            if _validate(body, args, ret, library) != ret:
                raise ValueError('stored type mismatch')
            concept = library._make(name, args, ret, body, kind, json.loads(examples))
            if not all(concept.fn(*inputs) == output for inputs, output in json.loads(checks)):
                raise ValueError('stored validation failed')
            library.concepts[name] = concept
        return library

    def learn(self, library: Library, name: str, examples, verification=(), **search_options) -> Acquisition:
        if name in library.concepts or self.db.execute('SELECT 1 FROM concepts WHERE name=?', (name,)).fetchone():
            raise ValueError(f'concept already exists: {name}')
        if not examples:
            raise ValueError('at least one example required')
        concept = library.learn(name, examples, register=False, **search_options)
        if concept is None:
            return Acquisition('not_found')
        return self.acquire(library, concept, verification)

    def acquire(self, library: Library, concept, verification=()) -> Acquisition:
        if concept.name in library.concepts or self.db.execute('SELECT 1 FROM concepts WHERE name=?', (concept.name,)).fetchone():
            raise ValueError(f'concept already exists: {concept.name}')
        if concept.kind not in ('learned', 'told', 'set') or concept.ret not in _TYPES:
            raise ValueError('unsupported concept')
        body = _tree(concept.body)
        if _validate(body, concept.args, concept.ret, library) != concept.ret:
            raise ValueError('concept type mismatch')
        verification = list(verification)
        training_inputs = {tuple(inputs) for inputs, _ in concept.examples}
        if any(tuple(inputs) in training_inputs for inputs, _ in verification):
            raise ValueError('verification inputs must be independent of training inputs')
        checks = list(concept.examples) + verification
        passed = 0
        for inputs, expected in checks:
            try:
                if concept.fn(*inputs) == expected:
                    passed += 1
            except Exception:
                pass
        if passed != len(checks):
            return Acquisition('rejected', concept, passed, len(checks))
        if not verification:
            return Acquisition('candidate', concept, passed, len(checks))
        with self.db:
            self.db.execute('INSERT INTO concepts VALUES (?,?,?,?,?,?,?,?,1)', (
                concept.name, json.dumps(concept.args), concept.ret,
                json.dumps(body), concept.kind, json.dumps(concept.examples),
                json.dumps(checks), json.dumps(sorted(set(_names(body))))))
        library.concepts[concept.name] = concept
        return Acquisition('acquired', concept, passed, len(checks))
