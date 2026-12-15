# Verified project experience

- Built an opt-in Python retrieval pipeline with incremental SQLite indexing, embedded Qdrant, BM25 and reciprocal rank fusion for a local voice assistant.
- Created 140 labeled synthetic queries and measured Recall@5 of 0.87 for hybrid retrieval versus 0.83 for FTS5 on 100 answerable held-out queries. Identified false positives on all 12 hybrid negative cases.
- Implemented a LangGraph workflow with typed responses, bounded retries, citation checks and read-only MCP tools. Tested invalid citations, cancellation, rate limits and denied documents.
- Validated 111 automated tests on Linux and verified a non-root Docker Compose simulation using health and configuration requests.
