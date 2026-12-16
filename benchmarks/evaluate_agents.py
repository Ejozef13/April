"""Synthetic-only agent evaluation. Local Ollama generation and judging are opt-in."""

import argparse
import asyncio
import json
import statistics
import tempfile
import time
from pathlib import Path

from april.agent import Answer, generate, workflow
from april.config import Config
from april.rag import sync

from .evaluate_retrieval import corpus


async def fixture(c, q, sources):
    key = next(iter(sources))
    return Answer(answer=sources[key], citations=[key]), 0


async def main(live, judge):
    with tempfile.TemporaryDirectory() as d:
        root = Path(d) / "docs"
        root.mkdir()
        cases = corpus(root)
        c = Config(
            document_roots=[str(root)],
            documents_index_path=d + "/idx",
            rag_denied=["1/restricted.md"],
            rag_mode="fts",
        )
        sync(c)
        graph = workflow(c, generate if live else fixture)
        if judge:
            import os

            os.environ["DEEPEVAL_TELEMETRY_OPT_OUT"] = "YES"
            from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric
            from deepeval.models import OllamaModel
            from deepeval.test_case import LLMTestCase

            evaluator = OllamaModel(model=judge, base_url=c.ollama_url)
            metrics = [
                AnswerRelevancyMetric(model=evaluator),
                FaithfulnessMetric(model=evaluator),
            ]
        rows = []
        for case in cases:
            if case["split"] != "test":
                continue
            start = time.perf_counter()
            state = await graph.ainvoke({"query": case["q"]})
            result = state["result"]
            row = {
                "ms": 1000 * (time.perf_counter() - start),
                "attempts": state.get("attempts", 0),
                "invalid": state.get("invalid", 0),
                "ok": state["status"] != "fallback",
                "tokens": state.get("tokens", 0),
            }
            if case["gold"]:
                row["exact_citation_set"] = set(case["gold"]) == set(result.citations)
            else:
                row["abstained"] = result.answer == "Unknown"
            if judge and result.citations:
                test = LLMTestCase(
                    input=case["q"],
                    actual_output=result.answer,
                    retrieval_context=[s["excerpt"] for s in state["sources"]],
                )
                for metric in metrics:
                    await metric.a_measure(test)
                    row[type(metric).__name__] = metric.score
            rows.append(row)
        times = sorted(r["ms"] for r in rows)
        print(
            json.dumps(
                {
                    "generator": c.model if live else "first passage fixture",
                    "judge": judge,
                    "n": len(rows),
                    "median_ms": statistics.median(times),
                    "p95_ms": times[int(0.95 * len(times))],
                    "invalid_rate": sum(r["invalid"] for r in rows)
                    / max(1, sum(r["attempts"] for r in rows)),
                    "means": {
                        k: statistics.mean(float(r[k]) for r in rows if k in r)
                        for k in sorted(set().union(*rows))
                    },
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--judge")
    args = p.parse_args()
    if args.judge and not args.live:
        p.error("Use --live with --judge")
    asyncio.run(main(args.live, args.judge))
