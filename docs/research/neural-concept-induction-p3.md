# P3: Neural ranking of executable concepts

## Question
Can a learned observation/program compatibility model prioritize executable definitions that generalize to operator compositions absent from training?

## Method
- Integer domain, two input variables.
- Primitive vocabulary: x, y, add, sub, mul, sq, abs.
- Enumerate 242 syntactically distinct programs with up to two operator levels and at most one non-leaf child per binary node.
- 208 training definitions, 32 held-out definitions. Six root/first-child operator pairs withheld, including square-of-add and square-of-subtract.
- Mean-pooled observation MLP and GRU program encoder; cosine similarity and in-batch contrastive loss.
- 600 optimization steps, batch 64, eight support examples per episode, one independent query.
- Three seeds: 7, 11, 19; 200 episodes per split per seed.
- Compare top-16 neural ranking, top-16 random ordering, and all 242 definitions.
- All methods use the same exact verifier. A checked subset with a single consistent output is provisional, not proof of uniqueness in the full grammar.

## Local CPU results

Run with OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m hsci.concept_brain.p3.

Aggregated across three seeds (600 episodes per split):

| Split | Method | Correct | Answered | Target in search | Definitions checked |
|---|---|---:|---:|---:|---:|
| Seen | Neural top-16 | 390 | 392 | 279 | 9600 |
| Seen | Random top-16 | 159 | 160 | 32 | 9600 |
| Seen | Exhaustive | 596 | 596 | 600 | 145200 |
| Held-out | Neural top-16 | 212 | 212 | 121 | 9600 |
| Held-out | Random top-16 | 136 | 136 | 38 | 9600 |
| Held-out | Exhaustive | 599 | 599 | 600 | 145200 |

Four unit tests passed locally. Full repository CI has not been run. Neural search improves answer coverage at equal verification budget but is inferior to exhaustive search on this small grammar. Two seen neural answers were incorrect; exact support consistency alone does not ensure query generalization. Exhaustive abstained in four seen and one held-out episode because consistent programs disagreed on the query.

## Limitations
This is a neural ranker over an explicitly enumerated grammar, not unrestricted concept generation. The held-out split withholds root/first-child operator pairs, not all equivalent semantic functions. No constants, recursion, language, persistent concept store, learned primitive semantics, real-world data, or direct P1/P2 comparison. Candidate programs may be observationally equivalent. The answer returned after truncated search is provisional; only full-pool disagreement detection is complete within the grammar. No novelty or general intelligence claim.

## Next experiment
Evaluate adaptive support selection to distinguish competing verified definitions, expand grammar and numeric ranges, test semantic equivalence splits, and compare neural ranking with symbolic heuristics and direct regression under matched episodes.
