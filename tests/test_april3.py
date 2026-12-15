import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from april.azure_search import search_public
from april.cli import app
from april.evidence import assess
from april.rag import device, sync
from april.server import create_app
from benchmarks.evaluate_retrieval import HERE, corpus, score
from benchmarks.scenarios import agents, demo, fixture, security
from benchmarks.study import bootstrap, classification, percentile


class EvidenceTests(unittest.TestCase):
    def test_ranking(self):
        s = score(["x", "a"], ["a", "b"])
        self.assertEqual(s["precision@5"], 0.2)
        self.assertEqual(s["recall@5"], 0.5)
        self.assertEqual(s["mrr"], 0.5)
        self.assertAlmostEqual(s["ndcg@5"], 0.3868528072)
        self.assertEqual(score([], []), {"abstention": 1})

    def test_confusion(self):
        r = classification(
            [
                (True, 0.6, True),
                (False, 0.9, False),
                (True, 0.5, False),
                (False, 0, False),
            ],
            0.6,
        )
        self.assertEqual(r["f1"], 0.5)
        self.assertEqual(r["selective_risk"], 0.5)
        self.assertEqual(bootstrap([1, 1], 42), [1, 1])
        self.assertEqual(percentile([9, 3, 7, 5], 0.5), 5)

    def test_threshold(self):
        self.assertTrue(assess("claims policy", {"1": "claims"}, 0.5).ids)
        self.assertFalse(assess("claims policy", {"1": "claims"}, 0.51).ids)
        self.assertFalse(assess("claims and policy", {"1": "claims"}, 0.1).ids)
        with self.assertRaises(ValueError):
            assess("x", {}, 0)

    def test_disagreement(self):
        self.assertEqual(
            assess(
                "policy deadline",
                {"1": "Policy deadline: three", "2": "Policy deadline: four"},
            ).reason,
            "conflicting_evidence",
        )
        self.assertEqual(
            assess("policy", {"1": "policy 1", "2": "policy 2"}).reason, "clarify"
        )

    def test_immutable_cases(self):
        with tempfile.TemporaryDirectory() as d:
            cases = corpus(Path(d))
            self.assertEqual(
                cases,
                [
                    json.loads(line)
                    for line in (HERE / "queries.jsonl").read_text().splitlines()
                ],
            )
            self.assertEqual(
                sum(x["split"] == "test" and not x["gold"] for x in cases), 12
            )

    def test_rebuild(self):
        with fixture() as c:
            self.assertEqual(sync(c, force=True)["chunks"], 8)

    def test_api_search(self):
        with (
            fixture() as c,
            TestClient(create_app(c), base_url="http://localhost") as client,
        ):
            client.headers["x-april-client"] = "local"
            a = client.post("/api/search", json={"query": "claims intake"})
            b = client.post("/api/search", json={"query": "restricted notes"})
            self.assertTrue(a.json()["sources"])
            self.assertNotEqual(a.headers["x-request-id"], b.headers["x-request-id"])
            self.assertFalse(b.json()["sources"])
            self.assertNotIn("Cobalt", b.text)
            self.assertIn("april_requests_total", client.get("/api/metrics").text)

    def test_azure_mock(self):
        response = httpx.Response(
            200,
            json={"value": [{"id": "doc"}]},
            request=httpx.Request("POST", "https://example.com"),
        )
        with (
            patch.dict("os.environ", AZURE_SEARCH_QUERY_KEY="fixture"),
            patch("april.azure_search.httpx.post", return_value=response) as send,
        ):
            self.assertEqual(search_public("example", "docs", "query"), [{"id": "doc"}])
            with self.assertRaises(ValueError):
                search_public("bad/host", "docs", "query")
            send.assert_called_once()

    def test_gpu(self):
        self.assertEqual(device("cpu"), "cpu")
        with (
            patch.dict(
                "sys.modules", torch=SimpleNamespace(version=SimpleNamespace(hip=None))
            ),
            self.assertRaises(RuntimeError),
        ):
            device("rocm")

    def test_cli(self):
        # The MCP SDK captures stderr at import. Load before Click redirects it.
        from april.mcp_tools import server

        self.assertIsNotNone(server)
        runner = CliRunner()
        with fixture() as c, patch("april.cli.load_config", return_value=c):
            for args in [
                ["index", "status"],
                ["index", "rebuild"],
                ["search", "claims intake"],
                ["tools", "list"],
                ["tools", "inspect", "search_documents"],
                ["demo"],
                ["trace", "what time is it"],
            ]:
                result = runner.invoke(app, ["--json", *args])
                self.assertEqual(result.exit_code, 0, (result.output, result.exception))
                self.assertTrue(json.loads(result.stdout))

    def test_security(self):
        r = security()
        self.assertTrue(all(r["checks"].values()))
        self.assertEqual(r["legitimate_success"], 1)

    def test_insurance(self):
        r = demo()
        self.assertEqual(r["abstention"], 1)
        self.assertEqual(r["recall"], 1)
        self.assertEqual(r["field_recall"], 1)


class AgentTests(unittest.IsolatedAsyncioTestCase):
    async def test_scenarios(self):
        result = await agents()
        self.assertEqual(result["task_completion"], 1)
        self.assertTrue(any(x["model_calls"] == 2 for x in result["traces"]))
