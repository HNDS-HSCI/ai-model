# HSCI Concept Learning Machine — Architecture RFC

Status: proposed research architecture, not an implemented or experimentally validated replacement.
Repository: HNDS-HSCI/ai-model. Scope: hsci/mind/ concept learning and its integration with the existing Mind.
Working name: HSCI Concept Learning Machine (CLM).

## 1. Research objective

Build a persistent, concept-native continual learning system that acquires reusable executable knowledge from limited evidence, composes prior knowledge into new capabilities, revises incorrect hypotheses and explains its reasoning. The central research question is whether explicit concept acquisition can improve sample efficiency, retention, transfer and search cost relative to suitable baselines. This is not a claim of novel science, general intelligence, or superiority to Transformers.

## 2. Architectural position

CLM is not a Transformer, decoder-only language model, or token-prediction architecture. It does not require self-attention, next-token prediction, large-scale pretraining, or gradient updates to the concept store. It is a proposed combination of program synthesis, library learning, continual learning, symbolic reasoning, and optional learned search guidance. Existing neural perception or retrieval can remain as an adapter, not the source of verified truth.

| Dimension | Transformer | Proposed CLM |
|---|---|---|
| Core unit | Token representation | Typed executable concept |
| Core operation | Attention and feed-forward computation | Induction, composition, verification |
| Persistent knowledge | Weights or external memory | Versioned concept library, graph and evidence |
| Incremental teaching | Context, retrieval or parameter updates | Add, validate, revise and reuse concepts |
| Explainability | Indirect | Inspectable AST, dependencies and provenance |
| Neural dependency | Central | Optional search/retrieval guidance |
| Generalization | Learned statistical representations | Explicit inductive bias and compositional transfer |

A Transformer can also use tools, memory and symbolic solvers; explicit memory alone does not distinguish CLM. The distinguishing hypothesis is the acquisition of reusable executable abstractions as the primary learning operation.

## 3. Current repository boundary

Existing architecture describes a Mind with grammar/parser, SQLite knowledge base, reasoner, Z3 verifier, SymPy quantities, learner, semantic retrieval and explanation. The concept core has typed bottom-up search, reusable concepts, observational equivalence pruning, decision-list search and memoized execution. Keep those capabilities and their interfaces. Do not assume the merged concept-memory work is integrated into every path; inspect current code and tests before implementation. Existing documentation describes prior benchmark results; rerun and version them rather than treating them as evidence for this proposal.

## 4. Proposed system architecture

```mermaid
flowchart TD
    A[Teaching events / tasks / observations] --> B[Normalize and type]
    B --> C[Concept learner]
    C --> D[Retrieve relevant prior concepts]
    D --> E[Generate candidate ASTs and hypotheses]
    E --> F[Rank candidates: symbolic baseline or learned guide]
    F --> G[Evaluate and verify]
    G -->|insufficient evidence| H[Ask discriminating question / retain candidates]
    H --> A
    G -->|accepted| I[Versioned concept library]
    G -->|counterexample| J[Revise / supersede / invalidate]
    J --> I
    I --> K[Dependency and relation graph]
    I --> L[Execution and explanation]
    K --> C
    I --> D
    M[Experience and evidence log] --> C
    G --> M
    F --> N[Optional learned ranking model]
    N --> F
```

### 4.1 Concept representation

A concept has stable ID, name, kind (function, predicate, relation, rule, adapter), typed signature, executable AST or logical form, dependency IDs, version, provenance, evidence references, confidence/status, and creation/supersession metadata. Separate observed evidence from inferred hypotheses. A concept is executable only if its representation is supported by a trusted interpreter and its dependencies resolve.

Example: double(x) = multiply(x, 2); quadruple(x) = double(double(x)). The graph records quadruple → double → multiply. A concept can be reused without allocating a fixed neuron. Logical and relational concepts need distinct representations; an arithmetic AST cannot express all facts, defaults or causal relations.

### 4.2 Teaching event and learner

A TeachingEvent records source, modality, input/output examples or assertions, timestamp, optional labels and expected type. Proposed flow:

1. Normalize and identify representation/type.
2. Retrieve relevant concepts using signature, dependency and structural similarity.
3. Generate hypotheses from typed primitives and reusable concepts.
4. Rank by consistency, simplicity, coverage, novelty and search cost.
5. Execute against evidence; use exact symbolic checks where available.
6. Retain ambiguous hypotheses or request the most informative counterexample.
7. Commit accepted concept with evidence and dependencies, or reject with reason.
8. Re-evaluate affected dependents on revision.

Illustrative API (not current code):
```python
result = mind.teach(event)
mind.clarify(result.question, answer)
mind.execute("double", 5)
mind.explain(result.concept_id)
```

### 4.3 Verification and confidence

Example agreement is evidence, not proof of universal correctness. Distinguish candidate, empirically supported, verified within a stated domain, superseded and invalidated. Z3/SymPy can establish exact claims only for supported representations and assumptions. For finite examples, record coverage and counterexamples. Never label an unverified induction as mathematically proven. Preserve three-valued answer behavior: proven, disproven, unknown; optional probabilistic suggestions must be labeled.

### 4.4 Continual memory and revision

Persist concepts, versions, evidence, dependencies and event provenance. Updates should be atomic; use schema versioning and deterministic serialization. A contradiction should create a candidate revision or explicit conflict, not silently overwrite a trusted concept. Revalidate transitive dependents; retain history and rollback. Separate raw observations, learned hypotheses and accepted knowledge. Protect unrelated concepts through regression tests and dependency-aware invalidation.

### 4.5 Optional learned intuition

Start with deterministic ranking and no neural dependency. Later train a small ranking model from search traces: task/type features, candidate structure, dependency match, historical success and search cost. Score candidate relevance, not truth. Compare heuristic-only, learned-ranking and random/control conditions. A dynamic library requires features over candidates rather than one output neuron per concept. Avoid leakage from test tasks into ranking training.

## 5. Worked example: double

Given examples 3→6 and 5→10, candidates include x+2, 2*x, x+x and other equivalent programs. The first is inconsistent; 2*x and x+x agree. A structural prior may prefer a canonical multiplication form, but finite observations do not uniquely establish the intended rule. Store the canonical AST with evidence and domain assumptions; ask for a discriminating example when candidates differ on future inputs. If multiplication is absent from the primitive library, compose addition or explicitly report a capability gap. A later quadruple task should reuse double and demonstrate transfer by comparing search effort with a fresh library.

## 6. Interfaces and proposed implementation

- concept_core.py: preserve typed search, expose stable candidate/trace interfaces.
- concept_memory.py (if present in current branch): inspect actual schema and APIs before integration.
- concept_learner.py: TeachingEvent, Hypothesis, LearningResult, ConceptLearner.
- concept_store.py or extension of existing memory: transactional persistence and migrations.
- concept_graph.py: dependency traversal, impact analysis, cycle detection.
- concept_verifier.py: adapters to current verifier and domain checks.
- mind.py: narrow facade for teach, clarify, execute and explain.
- evaluation: deterministic fixtures, seeded streams and ablations.

Names are proposed, not mandatory; avoid duplicating existing classes. First implementation should support typed pure functions and finite examples, then relational and default reasoning through existing Mind interfaces.

## 7. Experimental protocol

### Hypotheses
H1: concept reuse reduces candidate expansions and wall-clock search cost on related tasks.
H2: persistent incremental acquisition improves retention relative to replay-free parameter updating on comparable toy tasks.
H3: active clarification reduces ambiguous concept errors per teaching example.
H4: learned ranking improves search cost over deterministic ranking without degrading held-out correctness.

### Metrics
- Accuracy on held-out tasks and out-of-distribution inputs.
- Teaching examples per accepted correct concept.
- Candidate expansions, execution calls, peak memory and wall-clock latency.
- Forward transfer: cost and accuracy on later related tasks.
- Retention: accuracy on earlier tasks after subsequent learning.
- Revision: correction success and unaffected-concept regressions.
- Calibration: fraction of accepted hypotheses contradicted by later evidence.
- Reproducibility: seeds, task splits, versions, hardware and dependency versions.

### Baselines and ablations
1. Existing concept search without persistence or reuse.
2. Persistent library with reuse, deterministic ranking.
3. Library with active clarification.
4. Library with learned ranking.
5. Relevant simple statistical or neural baseline where task format permits.
Ablate persistence, reuse, verification, active learning and ranking separately. Match task access, primitives, compute budget and train/test split. Report failures, confidence intervals where appropriate and raw results; no comparison to large language models without an actually comparable setup.

### Initial acceptance criteria (engineering, not performance promises)
- Restart persistence and deterministic replay.
- No silent mutation of accepted concepts.
- Counterexample invalidates or revises a concept with traceable impact.
- Dependency graph cycle and missing-reference checks.
- Existing Mind and concept tests remain green.
- Benchmark runner emits machine-readable metrics and version metadata.
- Repeated seeds and held-out evaluation before claiming improvement.

## 8. Roadmap

Phase 0: inspect merged concept memory, establish baseline and reconcile current docs/tests.
Phase 1: event and hypothesis types, pure-function learner, persistence and regression tests.
Phase 2: graph, revision, provenance and clarification.
Phase 3: relational/default integration with existing reasoner and verifier.
Phase 4: ranking traces and optional learned guide; compare against deterministic baseline.
Phase 5: reproducible benchmark report and research note.

## 9. Risks and open questions

- Search explosion as the library grows; use typed indexing, pruning, budgets and trace metrics.
- Underdetermination from few examples; maintain ambiguity and ask informative questions.
- Incorrect primitive bias; support explicit adapters and report unsupported modalities.
- Concept drift and cascading revisions; version and revalidate dependencies.
- Overfitting to synthetic tasks; separate generated and real tasks, report domain limits.
- Logical proof scope; proof applies to formalized assumptions, not arbitrary natural language.
- Neural ranking may add cost or bias; retain deterministic baseline and disable switch.
- Security: execute only trusted AST primitives; no arbitrary Python evaluation.
- Novelty requires literature review and empirical comparison; architecture naming is provisional.

## 10. Decision record

Proposed direction: concept-native CLM with optional learned search guidance, no Transformer requirement. Preserve current Mind, concept search and verification rather than replacing them. This RFC documents design intent, not implementation approval or measured results. GitHub is canonical for code and implementation documentation; Notion holds durable research context and decision summaries.
