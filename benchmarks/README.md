# Reproduce the April benchmarks

From the checkout with the RAG dependencies installed, run

```bash
source .venv/bin/activate
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m benchmarks.evaluate_retrieval
python -m benchmarks.evaluate_agents
```

The first command regenerates results.json and results.md. The second emits JSON to stdout. The checked-in agents.json uses the deterministic fixture. The original synthetic corpus and query labels in this directory are dedicated to the public domain under CC0 1.0. Queries are generated from corpus.txt and captured in queries.jsonl for inspection. The scripts do not index the checkout or a memory vault. See [methodology and qualitative review](../docs/evaluation.md).

With local model weights and services provisioned, the following are separate experiments. Save current results before rerunning the retrieval command.

```bash
python -m benchmarks.evaluate_retrieval --encoder sentence-transformers/all-MiniLM-L6-v2 --rerank
python -m benchmarks.evaluate_agents --live
python -m benchmarks.evaluate_agents --live --judge llama3.2:3b
python -m benchmarks.evaluate_speech
```

The graph uses the default local qwen2.5:3b and FTS5. The optional judge requires DeepEval in the evaluation environment and the named Ollama model. Keep all tracing off. Measure faithfulness against retrieved passages and relevancy against questions. Evaluation with those external packages and model weights is pending.

Speech uses the 11-second JFK inaugural excerpt bundled with the pinned whisper.cpp checkout. The 1961 US presidential address is a federal government work in the US public domain. See the [JFK Library transcript and recording](https://www.jfklibrary.org/archives/other-resources/john-f-kennedy-speeches/inaugural-address-19610120). No audio is republished. The script creates a 22-second repetition and a seeded noisy copy, normalizes case and punctuation, and measures WER, CER, transcription time, RTF, synthesis and server time through generated WAV. Configure stt_model, voice, matching ONNX JSON, local Ollama, and CLI paths as in the companion setup. Verify the selected voice license. Run on the CPU build for comparable settings. Record actual GPU placement separately with ollama ps. This small single-speaker sample excludes microphone capture and playback. Cancellation and recovery are covered by simulated session tests. A live cancellation experiment remains outstanding.
