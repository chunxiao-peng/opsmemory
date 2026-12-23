import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from opsmemory.agents import run_baseline, run_retrieval, shared_memory_demo
from opsmemory.benchmark import run_benchmark
from opsmemory.data import DOCS, TASKS
from opsmemory.retrieval import LocalRetriever, MekoMCPClient, get_retriever


class TestData(unittest.TestCase):
    def test_ten_tasks_three_agents(self):
        self.assertEqual(len(TASKS), 10)
        self.assertEqual({t.agent for t in TASKS},
                         {"listing", "ads", "campaign"})

    def test_expected_docs_exist(self):
        ids = {d.id for d in DOCS}
        for task in TASKS:
            for doc_id in task.expected_doc_ids:
                self.assertIn(doc_id, ids)


class TestRetrieval(unittest.TestCase):
    def test_fallback_finds_cross_site_lock(self):
        hits = LocalRetriever().search(TASKS[0].query, limit=3)
        self.assertIn("rule-cross-site-lock", [d.id for d in hits])

    def test_shared_memory_recall(self):
        demo = shared_memory_demo(LocalRetriever())
        self.assertTrue(demo["recalled"])
        self.assertIn("fallback", demo["backend"])

    def test_no_env_means_labelled_fallback(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            retriever = get_retriever()
        self.assertIsInstance(retriever, LocalRetriever)
        self.assertIn("not Meko", retriever.name)


class TestMekoAdapter(unittest.TestCase):
    def test_from_env_requires_url_and_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(MekoMCPClient.from_env())
        env = {"MEKO_MCP_URL": "https://example.invalid/mcp",
               "MEKO_API_KEY": "test-key", "MEKO_DATAPACK_ID": "dp-1"}
        with mock.patch.dict(os.environ, env, clear=True):
            client = MekoMCPClient.from_env()
        self.assertEqual(client.datapack_id, "dp-1")

    def test_call_tool_sends_bearer_and_datapack(self):
        client = MekoMCPClient("https://example.invalid/mcp", "k", "dp-1")
        seen = {}

        def fake_rpc(method, params):
            seen.setdefault(method, []).append(params)
            if params.get("name") == "conversation_create":
                return {"content": [{"type": "text",
                                      "text": '{"id": "conv-1"}'}]}
            return {"content": [{"type": "text", "text": "hit one"}]}

        client._rpc = fake_rpc
        out = client.call_tool("context_search", {"query": "lock"})
        self.assertEqual(out, "hit one")
        args = seen["tools/call"][-1]["arguments"]
        self.assertEqual(args["datapack_id"], "dp-1")
        self.assertEqual(args["conversation_id"], "conv-1")
        self.assertEqual(seen["tools/call"][-1]["name"], "context_search")


class TestMekoQualityScoring(unittest.TestCase):
    def test_quality_matches_rule_text_not_hit_id(self):
        # A real context layer returns chunks with its own hit ids; the
        # expected rule must still score as present via its text.
        from opsmemory.data import Doc

        task = TASKS[0]
        expected = [d for d in DOCS if d.id in task.expected_doc_ids]

        class FakeMeko:
            name = "meko-cloud-mcp"

            def search(self, query, limit=3):
                return [Doc(f"meko-hit-{i}", "Meko context_search hit",
                            f"{d.title}\n{d.body}", ())
                        for i, d in enumerate(expected)]

        result = run_retrieval(task, FakeMeko(), seed=0)
        self.assertEqual(result.quality, 1.0)
        self.assertEqual(result.cited_doc_ids, list(task.expected_doc_ids))

    def test_quality_zero_when_rule_absent(self):
        from opsmemory.data import Doc

        class FakeMeko:
            name = "meko-cloud-mcp"

            def search(self, query, limit=3):
                return [Doc("meko-hit-0", "Meko context_search hit",
                            "Unrelated chunk about something else.", ())]

        result = run_retrieval(TASKS[0], FakeMeko(), seed=0)
        self.assertEqual(result.quality, 0.0)


class TestBenchmark(unittest.TestCase):
    def test_retrieval_uses_fewer_tokens_than_baseline(self):
        report = run_benchmark(LocalRetriever())
        self.assertEqual(report["baseline"]["runs"], 100)
        self.assertEqual(report["retrieval"]["runs"], 100)
        self.assertLess(report["retrieval"]["total_context_tokens_est"],
                        report["baseline"]["total_context_tokens_est"])
        self.assertFalse(report["meko_measured"])

    def test_single_runs(self):
        task = TASKS[2]  # ads stop-loss
        base = run_baseline(task, seed=0)
        retr = run_retrieval(task, LocalRetriever(), seed=0)
        self.assertEqual(base.quality, 1.0)
        self.assertLess(retr.context_tokens, base.context_tokens)


if __name__ == "__main__":
    unittest.main()
