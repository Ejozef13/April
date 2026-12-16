# Local observability lab

```bash
docker compose -f compose.monitor.yml up -d --build
docker compose -f compose.monitor.yml exec -T lab python < scripts/verify_monitor.py
docker compose -f compose.monitor.yml down
```

Allow Grafana to complete its first migration and Prometheus to start scraping before verification. The cloud build uses `docker build --secret id=trust,src=/etc/ssl/certs/ca-certificates.crt -t april-lab .` followed by `docker compose -f compose.monitor.yml up -d --no-build`. The lab is a separate loopback service with one synthetic document, no personal memory and no configured generation model. The three containers use the same Linux host network. Ports 8876, 9095 and 3095 are for April, Prometheus and Grafana respectively. Keep them private. Anonymous Grafana access has viewer privileges.

The script checks the provisioned dashboard by UID, sends a supported search, a missing-evidence query and a clock question, then checks the scraped counter. The first run observed 0 to 3 requests. The recording shows the repeat from 3 to 6. Dashboard panels include volume, latency, outcomes, errors, reported tokens, abstentions, clock and answer completions, and rejections. No real model usage was recorded. Empty graphs need samples. Token counts depend on successful backend responses.

Prometheus counters are local. OpenTelemetry spans cover retrieval, embeddings, reranking and generation when the provider is enabled. There is no remote exporter by default. Traces in the CLI expose the route, duration, outcome and retry counts. Keep SDK debug output and third-party tracing disabled for private requests.
