# Linux deployment

Use the [CPU install](../README.md) from a case-sensitive checkout. The older uppercase documents and new lowercase guides have distinct paths. The package provides the terminal entry point. The full retrieval and evaluation dependencies come from requirements-rag.txt. The original companion remains available with bash april.sh. Keep local TOML, credentials, documents and model files outside Git.

## Models

Activate the virtual environment and run the following on a machine with model registry access. Review the upstream licenses before downloading. The pinned encoder and reranker are Apache-2.0 MiniLM models. Each snapshot records the revision locally. Keep snapshots immutable and re-ingest after changing models.

```bash
python scripts/fetch_models.py
april --experiment experiments/neural.toml benchmark retrieval --neural
april --experiment experiments/neural.toml benchmark retrieval --neural --dataset squad
april --experiment experiments/neural.toml benchmark hardware --neural
ollama list
april --experiment experiments/neural.toml --model gpt-oss:20b benchmark generation --neural
```

Use the exact installed model name. If needed start Ollama locally, inspect the model card and pull the desired model first. The generation study uses six synthetic questions per method and compares closed-book, FTS and optionally neural variants. Its streaming measurements include prompt and completion counts, load duration, first nonempty content and decode speed when available. Keyword references and citation sets are weak proxies. For an optional local judge see [benchmark notes](../benchmarks/README.md). No paid service is required.

## AMD validation

Check `rocminfo`, `amd-smi` and the current AMD GPU, driver, Linux and PyTorch compatibility matrices. CachyOS and the target card require local verification. Use a separate Python environment with a supported ROCm build of PyTorch matching those versions. Install the other requirements without replacing that build. Never force a different GPU architecture to make detection pass.

```bash
python -c "import torch; print(torch.version.hip, torch.cuda.is_available(), torch.cuda.get_device_name())"
april doctor
april --experiment experiments/neural.toml benchmark hardware --compare-devices
april --experiment experiments/neural.toml --device rocm benchmark retrieval --neural
ollama ps
```

The code checks HIP and device placement, warms each workload, synchronizes GPU work and records peak allocated GPU bytes. PyTorch exposes ROCm devices through its cuda namespace. Ollama and whisper.cpp use separate runtimes. A successful encoder check establishes neither one's placement. Compare the same model, precision and batch size with no competing jobs.

## Voice and Docker

Run `bash scripts/setup_speech.sh` for the CPU CLI. Configure a verified Whisper model, a licensed Piper .onnx with matching JSON, and a local Ollama model as in [the stack guide](STACK.md). Use `april --json benchmark speech` for newline-delimited samples. Select a second model with another APRIL_CONFIG file. Time to first buffered audio, standalone model load time and physical playback require additional instrumentation.

For simulation only, run `docker compose up --build --wait` from the root. Verify `curl -fsS http://127.0.0.1:8765/health` and use `docker compose down` afterwards. The Linux host network keeps loopback checks intact. Rootless Docker may have separate loopback. In the managed cloud, pass the host trust bundle through BuildKit with `docker build --secret id=trust,src=/etc/ssl/certs/ca-certificates.crt -t april-april .` and use `docker compose up --no-build --wait`.

## Azure proof of concept

The optional [adapter](../april/azure_search.py) calls the lexical search endpoint for an existing public index with string key id and searchable, retrievable content. Supply a read-only query key via AZURE_SEARCH_QUERY_KEY in secure environment settings. Ingest only approved public records using a separately authorized importer. A future hybrid index would also need a vector field with matching embedding dimensions, a similarity profile and server-enforced filterable tenant metadata. The adapter currently has no vector ingestion or authorization filters. HTTP failures propagate. Only a mocked response and invalid hostname were tested. No cloud resource was provisioned. Check service capacity and billing before enabling it.
