# P1 — Raw demonstration concept induction

## Reproduce

```bash
python -m hsci.concept_brain.p1 --epochs 200 --seed 7
python -m pytest -q hsci/tests/test_concept_brain_p1.py
```

The network receives normalized raw support triples (x,y,output) and a query
(x,y). It mean-pools shared example embeddings, combines the resulting concept
state with a query embedding, and predicts a continuous output. Candidate
ranking uses distance to this prediction. It is not a fixed-class operation
classifier, but it is still bounded candidate ranking at evaluation.

Training families: affine combinations with coefficients -3..3 and product.
Held-out families: square of sum and square of difference. Affine/product
evaluation uses fresh episodes but not held-out affine coefficient combinations.

## CPU run (PyTorch 2.10.0, seed 7, 200 optimizer steps)

| Family | Correct / 512 | Accuracy | MAE (original units) |
|---|---:|---:|---:|
| Affine | 141 | 27.54% | 15.98 |
| Product | 89 | 17.38% | 40.30 |
| Square sum (held out) | 96 | 18.75% | 97.30 |
| Square difference (held out) | 116 | 22.66% | 100.64 |

Nine candidates; random-ranking chance 11.11%. One seed, no confidence
intervals, no claim of robust generalization. Candidate sets include local
and global distractors. The exact symbolic oracle has not been benchmarked
here. Earlier versions with symmetric distractors had target-position leakage
and are superseded.

## Limitations / next experiment

- Continuous regression does not establish an exact concept definition.
- Candidate ranking is not unrestricted output generation.
- No persistent concept registration or composition in this module yet.
- Compare against constant/linear regression, exact symbolic synthesis,
  random ranking, and a no-support neural ablation.
- Add held-out coefficient splits, multiple seeds, query-range extrapolation,
  and ambiguity tests before interpreting results.
- Preserve the symbolic baseline unchanged.
