# April architecture and baseline audit

The supplied checkout was on `work` at `97f3664`. Development uses `april-2-retrieval`. The original companion design remains in [ARCHITECTURE.md](ARCHITECTURE.md). Use a case-sensitive filesystem for these two paths.

| Area | Existing implementation | Extension boundary |
|---|---|---|
| Transport | `server.create_app` serves the web client, health, readiness, config and a loopback origin-checked WebSocket. `Session` serializes capture, lookup, reply, synthesis, playback acknowledgement and cancellation. | Opt-in live REST graph and metrics. The WebSocket retains its established generation and playback path. |
| Inference | `LocalBackends` runs whisper.cpp with four threads, streams local Ollama chat, invokes Piper and validates the WAV. `SimulationBackends` supplies fixtures. | Structured chat uses the configured loopback model. No speech model replacement. |
| Knowledge | `knowledge.py` routes explicit file, Gmail and SearXNG requests. `documents.py` rebuilds a private FTS5 database, verifies approved roots and uses quoted OR terms ranked by SQLite, capped at three. | Optional sidecar index and interchangeable ranking modes. |
| Personal state | `MemoryStore` manages a Markdown vault, explicit recall, automatic extraction, reminders and recent context. Retrieval replies bypass automatic fact extraction. | Benchmarks use temporary synthetic folders. The graph has no memory or write tools. |
| Actions | Clock routing, calendar, screen and debugging paths live in tools, assistant_actions, session and integrations. Direct user actions and confirmation checks precede sensitive work. | Model output cannot dispatch these actions. |
| Deployment | Linux scripts manage local services, private Ollama, optional Qt/Vosk, CalDAV and SearXNG. The original deploy folder contained search configuration. | Root Compose runs a simulation. GitHub Actions builds and tests, with benchmark artifacts. |

## Before editing

Python 3.12.14 on a four-vCPU x86-64 cloud allocation with a 32 GiB memory limit. No Radeon device was exposed. The original suite ran 100 cases in 8.792 s with 98 passes and two optional skips. A temporary legacy index of the original docs took 35.49 ms for 19 files and 177 chunks. Repeating wake phrase, memory, whisper, SearXNG and Ollama 20 times returned nonempty results each time. Median lookup was 0.251 ms and nearest-rank p95 was 0.603 ms. This measures local lookup cost only. The labeled comparison uses a different corpus.

## Local observability

Scrape `/api/metrics` at the loopback service with a local Prometheus instance, then import [the Grafana dashboard](../deploy/april-dashboard.json) using Prometheus as the default source. It shows stage latency, outcomes and error/fallback fraction for the REST graph. OpenTelemetry instrumentation uses the process provider. No exporter is configured. Configure the `april.audit` logger at INFO to collect JSON outcome records. The dashboard import and hosted workflow passed during April 3.0 development. See the [lab](observability.md).

## April 3.0

The April 2.0 checkpoint is commit 9f4a73b. The new development branch is april-3. The CLI delegates to the same configuration, index, graph and MCP functions. The retrieval-only POST endpoint exposes a structured evidence decision and selected passages. The graph uses the same gate before calling the local model. This is a single-process, single-owner architecture. The observability containers form an isolated demonstration. See [the engineering report](../reports/engineering.md) for evidence and remaining gaps.
