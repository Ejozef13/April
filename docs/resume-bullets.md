# Verified project experience

- Built an opt-in Python retrieval pipeline with SQLite FTS5, BM25, Qdrant and reciprocal rank fusion, improving Recall@5 from 83% to 87% on 100 answerable synthetic queries using LSA vectors.
- Evaluated 140 synthetic queries and 200 public SQuAD paragraph questions, reporting paired bootstrap intervals, ranking quality, evidence coverage and warm p95 latency.
- Added evidence filtering to a LangGraph assistant with Pydantic validation and read-only MCP tools, rejecting 12 of 12 synthetic negative requests while measuring a 22% false-abstention rate.
- Validated 125 automated tests locally and instrumented a FastAPI service with OpenTelemetry and Prometheus, verifying live request counts and an eight-panel Grafana dashboard in Docker.
