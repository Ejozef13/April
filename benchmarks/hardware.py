"""Measure the same fixed synthetic inputs on CPU and optional ROCm."""

import resource
import time
from dataclasses import replace
from pathlib import Path

from april.rag import Encoder, device

from .study import timings


def measure(c):
    import torch
    from sentence_transformers import CrossEncoder

    target = device(c.rag_device)
    if c.rag_encoder == "lsa":
        raise ValueError("Specify a neural encoder")
    texts = [
        line.split("|")[-1]
        for line in Path(__file__).with_name("corpus.txt").read_text().splitlines()
    ]
    queries = ["invoice reconciliation", "claim intake", "storage", "backup", "travel"]
    encoder = Encoder(c.rag_encoder, texts, c)
    ranker = CrossEncoder(
        c.rag_reranker, device=target, local_files_only=True, trust_remote_code=False
    )
    if encoder.model.device.type != target or ranker.device.type != target:
        raise RuntimeError("Unexpected device fallback")

    def barrier():
        if target == "cuda":
            torch.cuda.synchronize()

    def run(fn, n):
        fn()
        barrier()
        samples = []
        for _ in range(n):
            t = time.perf_counter()
            fn()
            barrier()
            samples.append(1000 * (time.perf_counter() - t))
        return timings(samples)

    if target == "cuda":
        torch.cuda.reset_peak_memory_stats()
    docs = run(lambda: encoder.encode(texts), 5)
    return {
        "device": c.rag_device,
        "hip": torch.version.hip,
        "batch": c.rag_batch,
        "passages": len(texts),
        "docs_per_second": 1000 * len(texts) / docs["mean_ms"],
        "document_batch": docs,
        "query_batch": run(lambda: encoder.encode(queries), 10),
        "rerank": run(
            lambda: ranker.predict(
                [(queries[0], x) for x in texts],
                batch_size=c.rag_batch,
                show_progress_bar=False,
            ),
            5,
        ),
        "peak_gpu_bytes": torch.cuda.max_memory_allocated()
        if target == "cuda"
        else None,
        "peak_process_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }


def compare(c):
    cpu = measure(replace(c, rag_device="cpu"))
    gpu = measure(replace(c, rag_device="rocm"))
    return {
        "cpu": cpu,
        "rocm": gpu,
        "embedding_speedup": gpu["docs_per_second"] / cpu["docs_per_second"],
    }
