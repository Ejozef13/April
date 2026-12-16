"""Predefined single-factor development experiments, separate from test runs."""

import json
import tempfile
from dataclasses import replace
from pathlib import Path

from april.config import Config
from april.evidence import assess
from april.rag import Search, sync

from .evaluate_retrieval import corpus
from .study import classification


def sweep():
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        root = p / "topics"
        root.mkdir()
        cases = [x for x in corpus(root) if x["split"] == "dev"]
        base = Config(
            rag_mode="hybrid",
            rag_encoder="lsa",
            document_roots=[str(root)],
            rag_denied=["1/restricted.md"],
            documents_index_path=tmp + "/index",
            rag_overlap=0,
        )
        for settings in [
            {},
            {"rag_size": 48},
            {"rag_size": 48, "rag_overlap": 12},
            {"rag_rrf": 10},
            {"rag_rrf": 100},
            {"rag_top_k": 1},
            {"rag_top_k": 5},
            {"rag_candidates": 5},
        ]:
            c = replace(base, **settings)
            sync(c)
            engine = Search(c)
            try:
                rows = []
                for case in cases:
                    ids = engine.search(case["q"], "hybrid", c.rag_top_k)
                    d = assess(case["q"], {i: engine.rows[i] for i in ids}, 0.01)
                    # Compare documents, since the shorter chunks change chunk IDs.
                    gold = {i.rsplit("#", 1)[0] for i in case["gold"]}
                    rows.append(
                        (
                            bool(gold),
                            d.score if d.ids else 0,
                            bool(gold) and gold <= {i.rsplit("#", 1)[0] for i in d.ids},
                        )
                    )
                out.append(
                    {
                        "overrides": settings,
                        "queries": len(rows),
                        "curve": [
                            classification(rows, t) for t in (0.2, 0.4, 0.6, 0.8, 1)
                        ],
                    }
                )
            finally:
                engine.close()
    return out


if __name__ == "__main__":
    print(json.dumps(sweep(), indent=2))
