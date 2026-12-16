"""Pin model repositories. Only request the files needed for local inference."""

import json
from pathlib import Path

from huggingface_hub import snapshot_download

models = {
    "encoder": (
        "sentence-transformers/all-MiniLM-L6-v2",
        "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    ),
    "reranker": (
        "cross-encoder/ms-marco-MiniLM-L6-v2",
        "233902d25c440f23af6f7d6e94d2946bac0bee0a",
    ),
}
for name, (repo, revision) in models.items():
    target = Path("models") / name
    snapshot_download(
        repo,
        revision=revision,
        local_dir=target,
        allow_patterns=[
            "README.md",
            "LICENSE*",
            "*.json",
            "vocab.txt",
            "model.safetensors",
        ],
        ignore_patterns=["onnx/*", "openvino/*"],
    )
    (target / "april_revision.json").write_text(
        json.dumps({"repo": repo, "revision": revision})
    )
