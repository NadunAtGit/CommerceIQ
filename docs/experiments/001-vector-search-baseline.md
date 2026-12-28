# Experiment 001: vector search only

**Setup:** bge-small-en-v1.5, cosine similarity, 92 questions with a known answer.

| Documents | Recall@1 | Recall@5 | Recall@10 | MRR |
|---|---|---|---|---|
| Active only | 0.42 | 0.75 | 0.86 | 0.61 |
| Active and expired | 0.44 | 0.78 | 0.86 | 0.63 |

**Target:** Recall@5 of at least 0.85. Not reached yet.

**Next:** add keyword search and a reranker (Phase 4).
