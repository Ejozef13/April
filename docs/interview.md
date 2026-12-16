# Interview preparation

## Thirty seconds

“I built April, a local voice assistant with a Jack Russell avatar. I added document search and measured where it failed. Combining BM25 and vector results improved synthetic Recall@5 from 83% to 87%, but it also returned irrelevant material for every negative example. I built an evidence check, tested what it rejected and documented its cost.”

## Ninety seconds

“April began as a voice project with Whisper, Ollama, Piper and persistent memory. I kept that interaction model and added a separate retrieval pipeline. I index approved documents with stable identifiers and content hashes. Sparse search finds exact terms, while local vectors in Qdrant provide a second ranking. Reciprocal rank fusion combines the two. The measured vectors came from LSA. The pretrained profile still needs model access.

“I evaluated both a synthetic collection and a SQuAD paragraph task. Fusion placed more correct passages in the top five, but FTS5 ranked the first relevant hit better on SQuAD. That changed how I presented the result. I also separated finding candidates from deciding whether to answer. The gate rejected all twelve synthetic negatives and withheld twenty-two valid requests.

“I exposed the workflow with FastAPI and a terminal CLI, added regression tests, and verified real requests changed Prometheus counters in a local Grafana deployment. The next step is independent evaluation of actual generated claims and their sources.”

## Five-minute walkthrough

1. **Minute one** — Show the companion screenshot and trace microphone, WebSocket, transcription, chat, synthesis and playback. Explain why memory is kept outside benchmark data.
2. **Minute two** — Run the insurance demo. Show an excluded document, the SQLite manifest, change detection and a two-source comparison. Explain the trusted single-user boundary.
3. **Minute three** — Sketch sparse and vector rankings. Compute an RRF example, then show the public and synthetic charts. Explain why a point estimate with an interval spanning zero is inconclusive.
4. **Minute four** — Show the evidence decision, failed-citation retry and approval controls. Explain why the clock can run without an LLM. Use the actual API rejection counts to describe backpressure.
5. **Minute five** — Open the monitoring lab, explain one counter and one histogram, then discuss pretrained validation, ROCm and the need for independent human labels.

## Questions to rehearse

- **Why not ship the hybrid default?** The negative and public selection errors are material. Evidence checks sacrifice coverage.
- **Can one document bypass the access policy?** The deny list is path-based. Copies, renames and stale snapshots require operational controls.
- **What is a valid but misleading citation?** A retrieved policy identifier attached to an unsupported statement. Entailment requires separate review.
- **What would you scale first?** Measure realistic queues and memory, then test a shared persistent vector service with per-user filtering and bounded workers.
- **What did you actually test with transformers?** Local randomly initialized interfaces, normalization, dimensions, reranking execution and cache deletion. No pretrained quality result.
- **How would you evaluate insurance utility?** Have domain experts label representative questions and escalation outcomes, then measure error severity by workflow without automating binding decisions.

See the [math guide](learning-guide.md) for metric examples.
