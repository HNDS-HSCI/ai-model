# HSCI Conceptual Substrate — Research Specification v0.1

Status: proposed, unvalidated. Scope: formal concept acquisition and derivation kernel; not general intelligence.

## Research question

Can a system acquire explicit definitions as data, derive consequences for unseen inputs, and extend its vocabulary without changing its reasoning engine? v0.1 tests teacher-supplied definitions and compositional derivation, not autonomous discovery, unrestricted language, or general intelligence.

## Existing HSCI and gap

- `hsci/mind/concept_core.py`: typed executable concepts, expression trees and enumerative synthesis over int/bool/str.
- `hsci/mind/concept_memory.py`: SQLite persistence, dependency validation, immutable names.
- `docs/mind/ARCHITECTURE.md`: existing logical reasoner and verifier direction.

Reuse or compare these. Do not claim they already form a unified conceptual substrate.

## Formal language

Many-sorted first-order term rewriting with ground natural arithmetic.

Sorts: Nat (nonnegative arbitrary precision integer), Bool, Prop, Entity (opaque).

Terms: variable, literal, constant, application f(t1,...,tn).
Propositions: equality, less-than, conjunction, negation, existential.
Declarations: ID, version, typed parameters, return sort, body, preconditions, source, dependencies.

Judgment: Gamma; Sigma |- t:T. Application requires exact argument sorts and arity. Equality requires matching sorts. Unknown symbols and ill-typed expressions are rejected. Definitions are acyclic, transparent and nonrecursive in v0.1. No arbitrary Python callbacks in teaching data.

## Semantics and rules

- add and mul evaluate exactly on ground Nat terms.
- lt evaluates only on ground Nat terms.
- Definition unfolding substitutes arguments capture-avoidingly.
- Equality is established by identical normal forms or checked congruence.
- Conjunction requires each conjunct proved.
- Existential introduction requires a concrete checked witness.
- Bounded search exhaustion returns UNKNOWN, never false.
- Trusted base: Python arbitrary precision arithmetic and independent trace replay; not equivalent to a foundational proof assistant.
- Budget: max depth 20, max nodes 10000; record actual values.

## Concept acquisition

Teaching transaction: parse -> type-check temporary environment -> extract references -> check missing dependencies and cycles -> commit atomically -> reload and validate.

Dependencies are structural references, not proof of semantic equivalence. Surface bindings are separate: (language, surface, concept ID, version, provenance). Ambiguous mappings remain ambiguous.

Example definitions:

```text
square(x:Nat):Nat = mul(x,x)
double(x:Nat):Nat = add(x,x)
triple(x:Nat):Nat = add(add(x,x),x)
```

Source and version are required. Existing names are immutable in v0.1.

## Derivation

Input: formal goal, environment snapshot, budget.

1. Type-check.
2. Normalize definitions and record each step.
3. Compare normal forms for equality.
4. For conjunction, prove children.
5. For existential goals, bounded deterministic witness enumeration and verification.
6. Emit PROVED or UNKNOWN, trace, dependency versions and resource counts.
7. Independent checker replays every step against the same environment.

Trace: step ID, rule, input, output, declaration version, parent steps. Hash canonical environment.

## Dataset

- bootstrap.jsonl: primitive signatures and arithmetic semantics.
- curriculum.jsonl: definitions and provenance, not answers.
- tasks.jsonl: held-out formal goals and expected status; never passed to teaching.

Example task: `square(double(7)) = 196`.

Validate JSON schema, unique IDs, types, licenses for external data, and splits by unseen values and compositions.

## Experiments

**E1 — definition-only:** teach square and double; test square(double(7))=196 and square(11)=121. Invalid or unsupported goals must not be marked proved.

**E2 — runtime extension:** register triple after initialization; test square(triple(4))=144 and double(square(5))=50. Restart from serialized environment; reproduce results without source modification.

**E3 — controlled baseline:** exact lookup vs reducer with definitions vs optional cached macro. Hold out values and compositions. Report solved/total, checker acceptance, expansions, time, serialized size. E3 tests compositional generalization, not autonomous discovery.

**E4 — later research:** automatically proposed macros vs no consolidation, same task and compute budget, independent holdout. Required before claiming abstraction learning.

## Failure criteria

Reject type errors, cycles, unknown references, forged traces and stale versions. Return UNKNOWN on resource exhaustion. Never call supplied definitions discovered. Never infer false from absence of proof. Never claim data efficiency from dataset size alone; measure engineering, search, runtime and representation costs.

## Implementation

```text
hsci/conceptual/
├── syntax.py
├── environment.py
├── reduce.py
├── search.py
├── checker.py
├── dataset.py
├── experiments/
└── tests/
```

Stdlib initially, pytest existing infrastructure, no production API changes.

- M0: baseline existing behavior.
- M1: AST and environment.
- M2: reducer and checker.
- M3: runtime teaching and persistence.
- M4: experiments and baseline report.
- M5: abstraction proposals only after M4.

Tests: type errors, cycles, unknown references, trace tampering, version mismatch, restart, budget exhaustion, held-out compositions.

## Research comparison

Lean: dependent type theory and proof-term checking, stronger and more mature.
DreamCoder: abstraction/library learning, direct prior art.
Dan et al. (2021): novel concepts as programs over existing concepts, direct prior art.

Potential HSCI contribution must be measured: versioned incremental concept acquisition, dependency-aware derivation and controlled evaluation. May be engineering integration rather than novel algorithm.

References:
- https://lean-lang.org/doc/reference/latest/
- https://lean-lang.org/doc/reference/latest/Elaboration-and-Compilation/
- https://pldi21.sigplan.org/details/pldi-2021-papers/55/DreamCoder-Bootstrapping-Inductive-Program-Synthesis-with-Wake-Sleep-Library-Learnin
- https://aclanthology.org/2021.findings-emnlp.177/

## Decision gates

G1: definition-only derivation without task-specific handlers.
G2: runtime extension and restart.
G3: held-out reuse vs lookup and no-consolidation.
G4: multilingual mapping to formal goals without answer leakage.

Non-goals: universal reasoning, physical grounding, autonomous science, unrestricted English, or superiority to Transformers.
