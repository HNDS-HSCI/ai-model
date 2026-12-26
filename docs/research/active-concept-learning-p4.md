# P4: Active concept learning

## Question
Can an exact version-space learner identify executable concepts with fewer teacher examples by choosing informative inputs?

## Method
- Reuse P3's 242-program bounded arithmetic grammar and its 208/32 structural split.
- P4 does not train a neural model. The split is retained for continuity, not evidence of neural generalization.
- Input domain: all 49 integer pairs in [-3,3]^2.
- Teacher: exact output of a target program in the candidate pool.
- Maintain all syntactically distinct programs consistent with observations.
- Active policy minimizes sum of squared partition sizes, equivalent to minimizing expected remaining hypotheses under a uniform syntactic prior.
- Random policy samples unseen inputs uniformly without replacement.
- Both policies stop when all surviving programs agree on every input in the finite domain, or when the teaching budget is exhausted.
- Evaluate answer coverage and correctness only on unobserved inputs. A consensus answer is not a proof outside the finite domain.
- Semantic duplicates are retained and weighted as separate syntactic hypotheses. This is a design choice, not a neutral prior over distinct functions.

## Results: budgets 0-4, random seed 7

Each row evaluates all 208 non-held and 32 held-composition target programs. Values are resolved targets / total targets.

| Budget | Seen active | Seen random | Held active | Held random |
|---:|---:|---:|---:|---:|
| 0 | 0/208 | 0/208 | 0/32 | 0/32 |
| 1 | 22/208 | 9/208 | 8/32 | 3/32 |
| 2 | 208/208 | 99/208 | 32/32 | 9/32 |
| 3 | 208/208 | 160/208 | 32/32 | 22/32 |
| 4 | 208/208 | 184/208 | 32/32 | 28/32 |

## Results: two-example maximum budget, seeds 0-9

All target programs are evaluated for every seed. Active selection is deterministic; the ten seeds vary random teaching selection.

| Group | Policy | Resolved | Mean teacher queries | Coverage on unobserved inputs |
|---|---|---:|---:|---:|
| Seen | Active | 2080/2080 (100%) | 1.894 | 100% |
| Seen | Random | 899/2080 (43.22%) | 1.948 | 55.57% |
| Held compositions | Active | 320/320 (100%) | 1.750 | 100% |
| Held compositions | Random | 118/320 (36.88%) | 1.909 | 48.00% |

All answered unobserved queries were correct for both policies because the target definition was in the full candidate pool and consensus was required. This is not an accuracy advantage over random when both answer; the advantage is greater coverage and more frequent finite-domain identification. Active policy uses full access to all candidate outputs on all 49 inputs and is computationally expensive relative to random selection.

## Registry
ConceptRegistry stores the full surviving equivalence class and its finite-domain signature. It refuses to promote unresolved concepts, checks integrity on reload, and abstains on out-of-domain inputs when stored definitions disagree. A checksum detects accidental modification, not malicious tampering or provenance.

## Reproduction
Run:
- python -m pytest -q hsci/tests/test_concept_brain_p4.py
- python -m hsci.concept_brain.p4

For the ten-seed budget-2 aggregate, sum evaluate(seed=s,budget=2) for s in range(10). Five unit tests passed locally; full repository CI was not run. Local git clone was unavailable due DNS, so the P3 execution and grammar functions were reproduced in the local harness and P4 source/tests were content-verified against GitHub.

## Limitations and next experiment
- The learner is exact symbolic active learning, not a neural active learner.
- All target concepts are known to be in the grammar; no out-of-grammar detection benchmark.
- Resolution is only over the finite domain, not proof of global equivalence.
- No noisy teachers, constants, natural language, real-world examples, or online neural weight updates.
- Registry is independent of the existing SQLite concept memory and not yet integrated.
- Next: train a neural query policy from exact active-learning traces, compare query quality, runtime and sample efficiency against random and exact policies, and test transfer to larger grammars and out-of-grammar targets.
