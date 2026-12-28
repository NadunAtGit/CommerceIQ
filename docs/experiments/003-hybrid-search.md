# Experiment 003: hybrid search

**Setup:** 92 questions, active documents only, 20 candidates from each search,
combined with Reciprocal Rank Fusion in Qdrant.

| Method | Recall@1 | Recall@5 | Recall@10 | MRR |
|---|---|---|---|---|
| Vector | 0.42 | 0.75 | 0.86 | 0.61 |
| Words (BM25, stemming) | 0.55 | 0.78 | 0.85 | 0.68 |
| Hybrid | 0.57 | 0.86 | 0.89 | 0.72 |

**Decision:** use hybrid search. It passes the target of Recall@5 = 0.85.

**Stemming:** hurts the word search alone (0.79 to 0.78), but helps hybrid
(0.84 to 0.86). That is about two questions, so the evidence is weak.

**Limits:** we chose the settings with the same questions that we score with.