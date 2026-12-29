# Experiment 005: questions about old rules

**Setup:** 92 questions, hybrid search with the reranker.

| Expired documents | Recall@1 | Recall@5 | Recall@10 |
|---|---|---|---|
| Always hidden | 0.62 | 0.88 | 0.90 |
| Always shown | 0.61 | 0.90 | 0.95 |
| Shown only for the past | 0.64 | 0.91 | 0.94 |

**Decision:** show them only when the question is about the past. Always showing
them scores about the same, but could give customers an old rule.

**Limits:** the rules were written after reading these questions, so real
questions will be recognised less often.