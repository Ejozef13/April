# April 3.0 preview

The april-3 branch preserves April 2.0 at 9f4a73b. This is a development preview. Existing desktop scripts and local memory remain in place. The installed april command now opens the engineering CLI. Run april-voice for the original launcher. Use a case-sensitive filesystem and keep local files private.

Highlights include a conservative evidence gate, synthetic insurance demo, paired retrieval studies, a real Grafana lab and regression CI. See [measured results and limits](reports/engineering.md), [installation](README.md), [CLI changes](docs/cli.md) and [local validation](docs/deployment.md). No pretrained quality, live generation, speech, GPU or cloud deployment result is included.

Rollback by setting rag_mode to legacy and removing the new deny list only after independently restricting the original approved roots. Never fall back to legacy for a collection requiring document exclusions. The private sidecar can be retained separately. No existing legacy index migration is needed.
