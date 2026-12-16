# April · Local AI Voice Assistant and Hybrid Document Search

[GitHub](https://github.com/Ejozef13/April) · [Engineering report](../reports/engineering.md) · [Terminal demo](../reports/demo.cast)

- Built a local-first voice assistant with Python, FastAPI and WebSockets, integrating Whisper.cpp transcription, Ollama inference, Piper speech synthesis and persistent Markdown memory.
- Combined BM25 keyword search and Qdrant vector search with reciprocal rank fusion, improving Recall@5 from 83% to 87% over SQLite FTS5 on 100 answerable synthetic queries.
- Developed a LangGraph workflow with Pydantic citation checks and read-only MCP tools. An evidence filter rejected all 12 synthetic negative queries and withheld 22 of 100 answerable queries.
- Validated 125 automated tests, automated regression checks and Docker builds with GitHub Actions, and verified request metrics in an eight-panel Grafana dashboard backed by Prometheus.

## Interview context

The retrieval comparison used CPU-based latent semantic analysis (LSA). On a separate SQuAD paragraph retrieval task, fusion achieved 89.4% Recall@5 versus 87.5% for FTS5 across 160 held-out questions. The confidence interval included zero improvement. These experiments measure source retrieval. They do not establish generated-answer accuracy, production business impact or pretrained model performance.
