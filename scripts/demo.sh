#!/usr/bin/env bash
set -eu
tmp=$(mktemp -d)
export APRIL_CONFIG="$tmp/config.toml"
mkdir "$tmp/approved"
printf 'document_roots = ["%s/approved"]\ndocuments_index_path = "%s/index"\nrag_mode="hybrid"\nrag_encoder="lsa"\nrag_denied=["1/reserves.md"]\nmemory_enabled=false\n' "$tmp" "$tmp" > "$APRIL_CONFIG"
echo 'Claims intake requires a policy number and incident date.' > "$tmp/approved/intake.md"
echo 'Restricted reserve details.' > "$tmp/approved/reserves.md"
echo 'Underwriting guidelines require roof age.' > "$tmp/approved/guidelines.md"
april doctor
april ingest
april index status
april --backend fts search 'claims intake'
april --backend dense search 'claims intake'
april search 'What does claims intake require?'
april search 'lunar orbit'
april search 'restricted reserve details'
april tools list
april --output "$tmp" benchmark retrieval > "$tmp/summary"
april --output "$tmp" report
docker compose -f compose.monitor.yml exec -T lab python < scripts/verify_monitor.py
