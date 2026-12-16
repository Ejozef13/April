# April retrieval · synthetic
112 held-out queries · 25 passages · x86_64 · warm latency in milliseconds.

| method | recall@1 | recall@5 | recall@10 | recall@20 | mrr | ndcg@5 | p50_ms | p95_ms | p99_ms | delta_recall5 | relative |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fts | 0.7 | 0.83 | 0.83 | 0.83 | 0.8133 | 0.8176 | 0.1019 | 0.1865 | 0.2852 | 0.0 | 0.0 |
| bm25 | 0.7 | 0.83 | 0.83 | 0.83 | 0.8133 | 0.8176 | 0.0785 | 0.1983 | 0.3212 | 0.0 | 0.0 |
| lsa | 0.74 | 0.87 | 0.89 | 0.89 | 0.8524 | 0.8545 | 0.7927 | 1.2691 | 1.6494 | 0.04 | 0.0482 |
| fusion | 0.71 | 0.87 | 0.89 | 0.89 | 0.8365 | 0.8428 | 0.9178 | 1.2589 | 1.4201 | 0.04 | 0.0482 |

![Recall vs K](recall.svg)

![NDCG@5 vs MRR](ranking.svg)

![Recall@5 vs P95 latency (ms)](latency.svg)

![Evidence selection risk vs Coverage](risk.svg)

![Answerability precision vs Answerability recall](precision.svg)
