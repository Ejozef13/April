# Indexing and ranking

Merge these settings into the ignored local TOML file. Use a dedicated folder with reviewed files and stable root order.

```toml
document_roots = ["/absolute/path/to/approved"]
documents_index_path = "artifacts/documents.sqlite3"
rag_mode = "hybrid"
rag_encoder = "lsa"
rag_size = 1200
rag_overlap = 200
rag_denied = ["1/finance/compensation.pdf"]
automatic_web_search = false
```

Run `.venv/bin/python -m april.rag` from the repository after changes. Restart April after editing configuration. The command refreshes a separate private SQLite file with a .rag suffix. A folder connector supplies relative paths and bounded bytes. The parser handles UTF-8 documents and code, plus text PDFs up to 100 pages through pypdf. No OCR is attempted. The ordinal and relative path identify a document. The raw SHA-256 identifies its version. Chunk numbers start at one. An edit may move a citation, so retain the index snapshot used for an audit.

A transaction deletes missing sources, skips unchanged indexed content and suppresses identical bytes after the first occurrence. Rejected documents are rescanned. Root, deny or chunk configuration changes require a refresh. The default chunk stride is 1,000 characters. Vectors are reconstructed in embedded in-memory Qdrant on the first dense query per worker and after index changes. Only text indexing is incremental. This design targets small collections.

| Mode | Ranking |
|---|---|
| legacy | Original index and CLI. Default for existing installations. Cannot enforce the new deny policy. |
| fts | Original FTS5 OR/rank semantics on the new passages, with variable cutoff for evaluation. |
| bm25 | BM25Okapi over word tokens, retaining positive scores. |
| dense | Cosine similarity in Qdrant, cutoff 0.10. |
| hybrid | Reciprocal rank fusion of the first 30 sparse and vector candidates, summing 1/(60 + one-based rank). |
| rerank | A local cross-encoder scores joint query and passage pairs from the first 30 fused results. |

For pretrained inference set `rag_encoder` to a local Sentence Transformers folder or the cached all-MiniLM-L6-v2 identifier. Set `rag_reranker` to a local cross-encoder or cache cross-encoder/ms-marco-MiniLM-L-6-v2. Both loaders require local files. Use a compatible PyTorch wheel for ROCm on the target machine. CPU is the tested installation. LSA fits character n-gram TF-IDF and truncated SVD on the corpus and has no pretrained semantic knowledge.

The optional `april.azure_search.search_public` adapter expects an Azure AI Search index with id and content fields and an AZURE_SEARCH_QUERY_KEY binding. Calling it transmits the query. It has no connection to local ingestion or automatic routing and remains unverified.

## April 3.0 updates

The original paragraph above describes the April 2.0 vector lifecycle. Neural profiles with an april_revision.json manifest now cache per-passage vectors in the private SQLite sidecar during explicit ingest. A fingerprint combines the snapshot manifest, requested dimension and passage text. Deletions remove cached rows in the indexing transaction. Keep model files immutable and run a forced rebuild if a local snapshot is edited in place. Qdrant itself still materializes per worker. LSA requires refitting the collection.

A separate [evidence check](benchmark-methodology.md) runs after ranking. The CLI can display raw authorized candidates with the candidates flag. The default evidence threshold is 0.6. Changes to device, retrieval depth, fusion offset and batch size are documented in the example experiment profiles. Treat all vector and text indexes as private.
