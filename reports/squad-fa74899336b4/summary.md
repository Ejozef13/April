# April retrieval · squad
160 held-out queries · 200 passages · x86_64 · warm latency in milliseconds.

| method | recall@1 | recall@5 | recall@10 | recall@20 | mrr | ndcg@5 | p50_ms | p95_ms | p99_ms | delta_recall5 | relative |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fts | 0.65 | 0.875 | 0.9125 | 0.9563 | 0.7507 | 0.7765 | 0.5131 | 0.7636 | 0.9835 | 0.0 | 0.0 |
| bm25 | 0.65 | 0.8688 | 0.9187 | 0.9688 | 0.752 | 0.7738 | 0.3996 | 0.6066 | 1.337 | -0.0063 | -0.0071 |
| lsa | 0.5188 | 0.8375 | 0.9437 | 0.9938 | 0.6526 | 0.6846 | 2.5011 | 3.1538 | 3.4352 | -0.0375 | -0.0429 |
| fusion | 0.6062 | 0.8938 | 0.9563 | 0.9812 | 0.7357 | 0.7674 | 3.2815 | 4.5694 | 6.5831 | 0.0187 | 0.0214 |

![Recall vs K](recall.svg)

![NDCG@5 vs MRR](ranking.svg)

![Recall@5 vs P95 latency (ms)](latency.svg)

![Evidence selection risk vs Coverage](risk.svg)
