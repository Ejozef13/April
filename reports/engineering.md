# April 3.0 engineering report

**Recommendation** — Keep the companion's existing default. The new gate rejected every negative request in the small synthetic test but gave up 22 answerable requests. The public experiment also shows that lexical coverage can select the wrong evidence.

## Scope and validation

Baseline 9f4a73b preserves the uncommitted April 2.0 work originally found at 97f3664. All 111 original tests passed before changes. Ranking and abstention metrics reproduced from the stored baseline. Warm latency varied across runs. The expanded local suite passed 125 tests, 66% statement coverage of april, on Python 3.12.14 x86-64 Linux with four CPU equivalents and a 32 GiB memory limit. The first [hosted regression](https://github.com/Ejozef13/April/actions/runs/49678628832) completed successfully. Check the latest branch run separately.

| Area | Implementation and evidence |
|---|---|
| Terminal and API | april/cli.py, server.py, agent.py, config.py, pyproject.toml. Typer and Rich commands, request IDs, bounded search, explicit rate limits and evidence-aware graph. |
| Index and assurance | april/rag.py, evidence.py, tests/test_april3.py, tests/test_model_interfaces.py. Versioned passage cache, local CPU and ROCm selection, conflict and ambiguity checks. |
| Experiments | benchmarks/study.py, scenarios.py, generation.py, development.py, hardware.py, report.py, evaluate_speech.py. Small versioned records with dependency and configuration metadata. |
| Deployment | Dockerfile, compose.monitor.yml, deploy/monitor, dashboard, scripts and regression workflow. [Terminal recording](demo.cast) uses only synthetic data. |

## Retrieval

| CPU study | Method | Recall@5 | MRR | NDCG@5 | Warm p95 ms |
|---|---|---:|---:|---:|---:|
| Synthetic | FTS5 | .830 | .813 | .818 | .187 |
| Synthetic | BM25 | .830 | .813 | .818 | .198 |
| Synthetic | LSA | .870 | .852 | .855 | 1.269 |
| Synthetic | Fusion | .870 | .837 | .843 | 1.259 |
| Public | FTS5 | .875 | .751 | .777 | .764 |
| Public | BM25 | .869 | .752 | .774 | .607 |
| Public | LSA | .838 | .653 | .685 | 3.154 |
| Public | Fusion | .894 | .736 | .767 | 4.569 |

Synthetic fusion gained 4 percentage points over FTS5, 4.82% relative, with a paired bootstrap interval of +1 to +8 points. Public fusion gained 1.875 points, 2.14% relative, with an interval from −1.875 to +6.25 points. The public result is inconclusive. The 200-passage task adapts SQuAD v1.1, 127,160 bytes of paragraph text and 200 origin judgments. The synthetic fixture contains 25 eligible passages and 150 positive judgment pairs across 140 rows. See [study design](../docs/benchmark-methodology.md).

[Synthetic HTML](synthetic-46e31c190010/index.html) · [Public CSV](squad-fa74899336b4/metrics.csv) · [Public plots](squad-fa74899336b4/summary.md) · [Development sweep](development.json)

![Synthetic answerability precision and recall](synthetic-46e31c190010/precision.svg)
![Public risk and coverage](squad-fa74899336b4/risk.svg)

## Answerability versus generation

In 112 synthetic test cases raw fusion returned candidates for all 12 negatives. At the 0.6 evidence threshold, TP/FP/TN/FN were 78/0/12/22. Precision was 1.00, recall .78, F1 .876, coverage .696, correct abstention 1.00 and false acceptance zero. Public source coverage was 125/160 with 23 incomplete evidence sets among accepts. The missing gold paragraph might have a valid substitute. No generated hallucination rate can be inferred.

The checksum-verified Ollama runtime started but had no installed models. The registry and model CDN rejected downloads. Miniature randomly initialized BERT networks exercised CPU encoding and cross-encoder execution, cache reuse and deletion. They supply no pretrained ranking scores. Live generation, judge agreement, tokens per second, answer faithfulness and unsupported-claim rates remain unmeasured. The [generation harness](../benchmarks/generation.py) uses synthetic reference terms. No human accuracy study was performed.

## Workflows and safety

The [eight graph scenarios](agents-cfc29ae93e96.json) matched all expected routes and statuses, including a simulated transient failure and invalid citations. Two retried, and p95 was 6.98 ms. These are fixture timings. Existing mocked tests exercise calendar approval and cancellation separately. [Synthetic insurance](insurance.json) returned seven expected citations across six positive lookups and two abstentions. Typed extraction matched nine of nine predefined fields.

All 17 [policy checks](security-c5031c69b3a0.json) passed, including pre-context exclusion. Six benign requests succeeded. PII precision was 1.0 and recall .75 across eight examples. The phone number was missed. This threat model is a single trusted account. No tenant isolation, certification or regulatory claim is implied.

## API performance and telemetry

[ASGI measurements](latency-8b829677c6db.json) used a warm retrieval-only endpoint, one process and 16 calls per level. No network transit, queue, speech or inference. Successful request latency excludes rejections. Short bursts are unsuitable for capacity planning.

| Concurrency | Successful requests per second | p50 / p95 / p99 ms | HTTP 429 |
|---|---:|---|---:|
| 1 | 818 | 1.07 / 2.07 / 2.07 | 0/16 |
| 2 | 466 | 1.75 / 4.50 / 4.50 | 8/16 |
| 4 | 318 | 2.81 / 3.54 / 3.54 | 12/16 |

Grafana returned the eight-panel dashboard by UID. Prometheus observed three requests per validation run. OpenTelemetry has instrumentation but no external collector. See [reproduction](../docs/observability.md).

## Open validation

Whisper and Piper CLIs are installed but model downloads were blocked. No WER, CER, real-time factor, live voice latency or physical cancellation results are available from this run. No AMD device was exposed. The Azure adapter has a mocked test only. No cloud resources were purchased. [Local reproduction](../docs/deployment.md) covers both model and hardware work. Next, validate the pinned models, independently label more negative and multi-document cases, run sustained load tests and review the most harmful false acceptances with a human evaluator.
