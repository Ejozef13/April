"""Random miniature networks exercise interfaces only. Never use them for quality metrics."""

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from april.rag import Search, sync
from benchmarks.scenarios import fixture


class LocalModelTests(unittest.TestCase):
    def test_inference_and_refresh(self):
        import torch
        from transformers import (
            BertConfig,
            BertForSequenceClassification,
            BertModel,
            BertTokenizer,
        )

        with (
            tempfile.TemporaryDirectory() as tmp,
            fixture() as base,
            torch.random.fork_rng(devices=[]),
        ):
            torch.manual_seed(4)
            config = BertConfig(
                hidden_size=16,
                num_hidden_layers=1,
                num_attention_heads=2,
                intermediate_size=32,
                vocab_size=10,
                num_labels=1,
            )
            vocab = [
                "[PAD]",
                "[UNK]",
                "[CLS]",
                "[SEP]",
                "[MASK]",
                "claims",
                "intake",
                "date",
                "require",
                "policy",
            ]
            tokenizer = BertTokenizer(
                vocab={word: i for i, word in enumerate(vocab)}, model_max_length=64
            )
            for folder, model in [
                ("encoder", BertModel(config)),
                ("reranker", BertForSequenceClassification(config)),
            ]:
                path = Path(tmp) / folder
                model.save_pretrained(path)
                tokenizer.save_pretrained(path)
                (path / "april_revision.json").write_text('{"revision":"fixture"}')
            c = replace(
                base,
                rag_mode="rerank",
                rag_encoder=tmp + "/encoder",
                rag_reranker=tmp + "/reranker",
                rag_dimension=8,
            )
            sync(c)
            with patch(
                "april.rag.Encoder",
                side_effect=AssertionError("re-encoded unchanged passages"),
            ):
                sync(c)
            s = Search(c)
            try:
                self.assertIn("1/intake.md#1", s.search("claims intake", "rerank", 10))
                self.assertEqual(s.encoder.encode(["claims"]).shape, (1, 8))
                self.assertEqual(
                    s.db.execute("select count(*) from vectors").fetchone()[0],
                    len(s.rows),
                )
            finally:
                s.close()
            (Path(c.document_roots[0]) / "intake.md").unlink()
            sync(c)
            s = Search(c)
            try:
                self.assertFalse(
                    s.db.execute(
                        "select 1 from vectors where id='1/intake.md#1'"
                    ).fetchone()
                )
            finally:
                s.close()
