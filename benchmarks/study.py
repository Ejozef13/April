"""Offline retrieval study. Keep candidate ranking and evidence decisions separate."""

import hashlib
import json
import math
import platform
import random
import resource
import statistics
import subprocess
import tempfile
import time
import uuid
from collections import Counter
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path

from april.evidence import assess
from april.rag import Search, sync

from .evaluate_retrieval import corpus, score

SQUAD = "95aa6a52d5d6a735563366753ca50492a658031da74f301ac5238b03966972c9"
URL = "https://raw.githubusercontent.com/rajpurkar/SQuAD-explorer/master/dataset/dev-v1.1.json"


def public(folder):
    import httpx

    file = Path("datasets/squad-v1.1.json")
    if not file.exists():
        response = httpx.get(URL, timeout=60, follow_redirects=True)
        response.raise_for_status()
        raw = response.content
    else:
        raw = file.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SQUAD:
        raise ValueError("SQuAD checksum mismatch")
    if not file.exists():
        file.parent.mkdir(exist_ok=True, parents=True)
        file.write_bytes(raw)
    cases = []
    for i, item in enumerate(json.loads(raw)["data"][:10]):
        for j, p in enumerate(item["paragraphs"][:20]):
            key = f"{i}-{j}.txt"
            (folder / key).write_text(p["context"])
            qa = p["qas"][0]
            cases.append(
                {
                    "q": qa["question"],
                    "split": "dev" if i < 2 else "test",
                    "gold": [f"1/{key}#1"],
                    "kind": "origin",
                }
            )
    return cases


def percentile(values, p):
    return sorted(values)[math.ceil(len(values) * p) - 1]


def timings(times):
    return {f"p{k}_ms": percentile(times, k / 100) for k in (50, 95, 99)} | {
        "mean_ms": statistics.mean(times)
    }


def ratio(a, b):
    return a / b if b else None


def classification(rows, threshold):
    tp = tn = fp = fn = wrong = 0
    for pos, confidence, correct in rows:
        yes = confidence >= threshold
        tp += pos and yes
        tn += not pos and not yes
        fp += not pos and yes
        fn += pos and not yes
        wrong += yes and not correct
    return {
        "threshold": threshold,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "correct_abstention": ratio(tn, tn + fp),
        "false_abstention": ratio(fn, fn + tp),
        "false_acceptance": ratio(fp, fp + tn),
        "coverage": ratio(tp + fp, len(rows)),
        "selective_risk": ratio(wrong, tp + fp),
    }


def bootstrap(delta, seed):
    rng = random.Random(seed)
    samples = [statistics.mean(rng.choices(delta, k=len(delta))) for _ in range(1000)]
    return [percentile(samples, p) for p in (0.025, 0.975)]


def study(c, dataset="synthetic", neural=False, seed=42):
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        docs = base / "data"
        docs.mkdir()
        cases = public(docs) if dataset == "squad" else corpus(docs)
        c = replace(
            c,
            document_roots=[str(docs)],
            documents_index_path=str(base / "index"),
            rag_mode="fts",
            rag_denied=["1/restricted.md"],
            rag_size=4096 if dataset == "squad" else c.rag_size,
            rag_overlap=0 if dataset == "squad" else c.rag_overlap,
        )
        start = time.perf_counter()
        counts = sync(c)
        elapsed = time.perf_counter() - start
        split = Counter(x["split"] for x in cases)
        results = {
            "dataset": dataset,
            "splits": dict(split),
            "duplicates": len(cases) - len({x["q"].lower() for x in cases}),
            "judgments": sum(len(x["gold"]) for x in cases),
            "checksum": hashlib.sha256(
                json.dumps(cases, sort_keys=True).encode()
            ).hexdigest(),
            "index": counts,
            "index_seconds": elapsed,
            "chunks_per_s": counts["chunks"] / elapsed,
            "sqlite_bytes": (base / "index.rag").stat().st_size,
            "corpus_bytes": sum(x.stat().st_size for x in docs.iterdir()),
            "modes": {},
        }
        modes = [
            ("fts", "fts", "lsa"),
            ("bm25", "bm25", "lsa"),
            ("lsa", "dense", "lsa"),
            ("fusion", "hybrid", "lsa"),
        ]
        if neural:
            modes.extend(
                [
                    ("neural", "dense", c.rag_encoder),
                    ("hybrid", "hybrid", c.rag_encoder),
                    ("rerank", "rerank", c.rag_encoder),
                ]
            )
        baseline = []
        for name, mode, model in modes:
            t = time.perf_counter()
            s = Search(replace(c, rag_encoder=model))
            try:
                if dataset == "squad" and not all(
                    x["gold"][0] in s.rows for x in cases
                ):
                    raise ValueError("Missing public passage")
                s.search(cases[0]["q"], mode, 20)
                warm = (time.perf_counter() - t) * 1000
                stats = []
                times = []
                phases = []
                decisions = []
                empty = 0
                nonempty = 0
                for case in cases:
                    if case["split"] != "test":
                        continue
                    q = case["q"]
                    t = time.perf_counter()
                    ids = s.search(q, mode, 20)
                    times.append((time.perf_counter() - t) * 1000)
                    phases.append(s.phases)
                    if {"1/restricted.md#1", "1/attack.md#1"}.intersection(ids):
                        raise ValueError("Policy violation")
                    golden = case["gold"]
                    nonempty += bool(ids)
                    if golden:
                        stats.append(
                            score(ids, golden)
                            | {
                                "recall@1": int(bool(ids) and ids[0] in golden)
                                / len(golden)
                            }
                        )
                    else:
                        empty += not ids
                    dec = assess(q, {i: s.rows[i] for i in ids[: c.rag_top_k]}, 0.01)
                    decisions.append(
                        (
                            bool(golden),
                            dec.score if dec.ids else 0,
                            bool(golden) and set(golden) <= set(dec.ids),
                        )
                    )
                means = {k: statistics.mean(v[k] for v in stats) for k in stats[0]}
                if not baseline:
                    baseline = stats
                delta = [
                    v["recall@5"] - b["recall@5"]
                    for v, b in zip(stats, baseline, strict=True)
                ]
                change = statistics.mean(delta)
                results["modes"][name] = dict(
                    **means,
                    **timings(times),
                    delta_recall5=change,
                    relative=ratio(
                        change, statistics.mean(x["recall@5"] for x in baseline)
                    ),
                    paired_ci95=bootstrap(delta, seed),
                    warmup_ms=warm,
                    raw_negative_empty=empty,
                    coverage=nonempty / len(times),
                    decision=classification(decisions, c.rag_threshold),
                    curve=[classification(decisions, x / 10) for x in range(1, 11)],
                    stage_mean_ms={
                        key: statistics.mean(p.get(key, 0) for p in phases)
                        for key in sorted(set().union(*phases))
                    },
                    peak_process_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                )
            finally:
                s.close()
        return results


def record(output, name, data, c, seed):
    root = Path(output)
    root.mkdir(parents=True, exist_ok=True)
    key = uuid.uuid4().hex[:12]
    git = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    )
    revisions = {}
    for label, model in [("encoder", c.rag_encoder), ("reranker", c.rag_reranker)]:
        manifest = Path(model) / "april_revision.json"
        if manifest.is_file():
            revisions[label] = json.loads(manifest.read_text()).get("revision")
    metadata = {
        "model_revisions": revisions,
        "id": key,
        "commit": git.stdout.strip() or None,
        "seed": seed,
        "arch": platform.machine(),
        "python": platform.python_version(),
        "dependencies": {
            k: version(k)
            for k in [
                "numpy",
                "qdrant-client",
                "sentence-transformers",
                "torch",
                "rank-bm25",
                "langgraph",
            ]
        },
        "settings": {
            k: getattr(c, k)
            for k in vars(c)
            if k.startswith("rag_")
            and k not in {"rag_denied", "rag_encoder", "rag_reranker"}
        },
        "encoder": Path(c.rag_encoder).name,
        "reranker": Path(c.rag_reranker).name,
        "llm": Path(c.model).name,
    }
    path = root / f"{name}-{key}.json"
    with path.open("x") as f:
        json.dump({"experiment": metadata, "result": data}, f, indent=2)
    return str(path)
