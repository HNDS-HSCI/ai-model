# P5: Neural active query policy

## Research question
Can a learned policy rank informative queries on unseen compositions and a larger input domain?

## Method
- P4 grammar: 242 programs; training targets 208, held structural compositions 32.
- Training input grid [-3,3]^2; evaluation [-4,4]^2.
- Three training seeds 7,11,19; 500 episodes each; Adam lr .001; width 64.
- Pairwise ranking loss on exact normalized squared partition-count scores.
- Random observation histories of 0-3 examples, not only oracle trajectories.
- Evaluation: random, exact active and neural policies; maximum two teacher queries.
- The neural network receives exact partition counts, sorted and normalized. It learns a ranking of a sufficient statistic, not concept discovery from raw observations. Exact partition construction remains necessary; no computational speedup claim.
- Verification: consensus among all surviving candidates, abstain if no consensus or empty version space.
- Missing targets: x^8, x^4+y^4, abs(x²-y²), all syntactically outside P3 grammar. These are three fixed stress cases, not a representative distribution.

## Results (aggregate across three seeds)
| Group | Policy | Resolved / episodes | Correct / answered |
|---|---|---:|---:|
| Seen | Random | 351/624 | 32683/32683 |
| Seen | Exact | 624/624 | 49593/49593 |
| Seen | Neural | 624/624 | 49593/49593 |
| Held | Random | 49/96 | 4515/4515 |
| Held | Exact | 96/96 | 7626/7626 |
| Held | Neural | 96/96 | 7626/7626 |
| Missing | Random | 3/9 | 45/238 |
| Missing | Exact | 0/9 | 0/0 |
| Missing | Neural | 0/9 | 0/0 |

Mean normalized selection regret: seen random 133.761/1185, held random 23.419/183, neural and exact 0.0 on these decisions. Neural and exact had 6/9 empty version spaces on missing targets; random 6/9 as well. The random policy's three apparent resolutions were wrong on most unobserved inputs. A finite-domain consensus does not certify an out-of-grammar target.

## Reproduction
python -m hsci.concept_brain.p5
python -m pytest -q hsci/tests/test_concept_brain_p5.py

Four unit tests passed in the local reconstructed P3/P4 harness. P3/P4 execution behavior was reconstructed for local experiments; full repository CI was not run. Evaluation targets repeat across seeds, so episodes are not independent targets. No runtime benchmark, larger grammar, checkpoint persistence, or raw-observation policy is included.

## Interpretation
The neural model reproduced exact query quality on this bounded task, but it was given the exact partition information and thus does not demonstrate independent neural concept acquisition or efficiency gains. The meaningful result is that conservative verification prevented incorrect answers on these missing cases at the cost of abstention. Next: learn query selection directly from candidate and observation encodings, without exact partition features at inference, and evaluate runtime, missing-target detection and larger grammars.
