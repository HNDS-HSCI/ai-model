# P2 relational concept induction

Run from repository root:
```bash
python -m hsci.concept_brain.p2
python -m pytest -q hsci/tests/test_concept_brain_p2.py
```

## Design
A shared example encoder maps normalized (x,y,result) triples into 64-dimensional states. A query-conditioned dot-product attention aggregates transformed support values; a continuous head predicts the normalized result. Training uses affine and product families, 200 optimizer steps, 128 episodes per step, five demonstrations per episode. Square-of-sum and square-of-difference are excluded from training. Three independent seeds: 7, 11, 19.

Memory persists support observations, not model weights. Embeddings are computed dynamically by the query-conditioned network; this is not a learned persistent concept-vector store. Ambiguity helper enumerates outputs of supplied consistent hypotheses; it is not neural hypothesis generation.

## Local CPU experiment (PyTorch 2.10.0+cpu)
Nine candidate outputs, mixed local and global distractors, random rank chance 11.11%. 512 episodes per family per seed.

| Family | Seed 7 accuracy / MAE | Seed 11 | Seed 19 |
|---|---|---|---|
| Affine | 24.80% / 23.13 | 23.44% / 23.37 | 20.51% / 25.42 |
| Product | 26.37% / 20.65 | 24.41% / 21.34 | 25.00% / 20.34 |
| Square sum (unseen) | 5.86% / 105.65 | 5.47% / 102.33 | 4.30% / 97.21 |
| Square diff (unseen) | 12.30% / 110.74 | 13.87% / 112.29 | 11.91% / 112.07 |

MAE is in original output units. Local run of this implementation; not remote CI. No paired P1 evaluation on identical episodes; do not interpret as an architecture improvement. Four local unit tests pass.

## Limitations
No unrestricted exact execution, concept composition, learned hypothesis generation, persistent neural embeddings, or evidence of transfer to held-out nonlinear families. Attention is query-conditioned but not explicit pairwise support comparison. Next: paired baseline evaluation, held-out affine coefficients, extrapolation, exact symbolic oracle, and hypothesis induction.
