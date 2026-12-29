# Experiment 004: reranker

**Setup:** 92 questions, active documents only. The reranker reads the first 20
chunks of the hybrid search. Times are from a computer without a graphics card.

| Reranker | Recall@1 | Recall@5 | MRR | Seconds per question |
|---|---|---|---|---|
| None | 0.57 | 0.86 | 0.72 | |
| ms-marco-MiniLM-L6-v2 | 0.54 | 0.82 | 0.69 | 0.6 |
| ettin-reranker-17m-v1 | 0.61 | 0.84 | 0.73 | 0.3 |
| ettin-reranker-32m-v1 | 0.62 | 0.88 | 0.75 | about 1 |

ettin-reranker-68m-v1 and bge-reranker-base were too slow to finish.

**Decision:** use ettin-reranker-32m-v1.

**Limits:** vague questions got worse (Recall@1 from 0.18 to 0.09), and every
question takes about a second longer.