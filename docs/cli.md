# April terminal guide

Install from the [README](../README.md) and activate the virtual environment. Run `april --help` or `april benchmark --help`. Global options precede commands. Set APRIL_CONFIG to the path of a private TOML file. See [index configuration](rag-pipeline.md). The CLI's explicit index and document commands use the sidecar FTS mode when the companion is configured for legacy search. They never read personal memory.

```bash
april --plain doctor
april --json models list
april tools inspect search_documents
april ingest
april index status
april index rebuild
april --backend bm25 --top-k 5 search 'claims intake' --candidates
april --experiment experiments/lsa.toml search 'claims intake'
april --threshold 0.6 --model gpt-oss:20b ask 'Which forms are required for claims intake?'
april trace 'what time is it'
april chat
april demo
april serve
```

Ingest refreshes changed content. Rebuild forces a full refresh. Search returns the decision and selected passages. The candidates flag intentionally shows the authorized ranking before evidence filtering. Ask uses local generation. Trace omits arguments and answers. Chat is an interactive loop of independent questions. Use `april-voice` for the original launcher. With live mode and a nonlegacy index, run from another terminal

```bash
curl -fsS http://127.0.0.1:8765/api/search -H 'X-April-Client: local' -H 'Content-Type: application/json' -d '{"query":"claims intake"}'
april monitor
```

Use `--no-color`, `--plain` or `--json` for captured output. Use `--non-interactive` to prevent entering chat. Verbose mode lets exceptions propagate, so review traces before sharing. Reports are created under experiments/runs by default.

```bash
april --seed 42 --output experiments/runs benchmark retrieval
april benchmark retrieval --dataset squad
april benchmark agents
april benchmark security
april benchmark latency
april benchmark hardware
april report
april benchmark compare reports/synthetic-46e31c190010.json "$(ls -t experiments/runs/synthetic-*.json | head -1)"
```

The compare command checks the query and label checksum, then reports Recall@5 differences. Check corpus and settings separately. The report command renders retrieval records once. For a local recording start the [monitoring lab](observability.md), install asciinema and run `asciinema rec -c 'bash scripts/demo.sh' april.cast`. Replay with `asciinema play reports/demo.cast`. The recording contains real terminal output. No real policies or LLM answers are used.
