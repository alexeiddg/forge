import csv
import json
import unittest
from pathlib import Path

from scope.limited import assess
from scope.packets import packets


class Review(unittest.TestCase):
    def check_turn(self, events, code=0):
        start = [dict(type="thread.started"), dict(type="turn.started")]
        final = dict(
            type="item.completed",
            item=dict(type="agent_message", phase="final_answer", text="CLEAR - result matched"),
        )
        return assess(
            map(
                json.dumps,
                start
                + events
                + [
                    final,
                    dict(type="turn.completed", usage=dict(input_tokens=100, output_tokens=6)),
                ],
            ),
            code,
        )

    def test_no_tools(self):
        self.assertEqual(self.check_turn([])[0], "CLEAR - result matched")
        for kind in (
            "tool_call",
            "mcp_tool_call",
            "command_execution",
            "file_change",
            "web_search",
            "unknown",
        ):
            for phase in ("item.started", "item.completed"):
                with self.subTest(kind=kind, phase=phase), self.assertRaises(ValueError):
                    self.check_turn([dict(type=phase, item=dict(type=kind))])

    def test_untrusted_or_incomplete(self):
        for event in (
            dict(type="error"),
            dict(type="turn.failed"),
            dict(
                type="item.completed",
                item=dict(type="agent_message", phase="final_answer", text="REVISE - bad"),
            ),
        ):
            with self.assertRaises(ValueError):
                self.check_turn([event])
        with self.assertRaises(ValueError):
            self.check_turn([], 1)
        with self.assertRaises(ValueError):
            assess([], 0)

    def test_packet_results_cover_both_models(self):
        with (Path(__file__).parent / "scope" / "reviews.csv").open(newline="") as f:
            records = list(csv.DictReader(f))
        expected = {
            (model, str(i), case, verdict)
            for model in ("sol", "astra")
            for i, (case, verdict, _) in enumerate(packets())
        }
        self.assertEqual(len(records), len(expected))
        self.assertEqual(
            {(r["model"], r["packet"], r["case"], r["expected"]) for r in records},
            expected,
        )
        rejected = [r for r in records if r["verdict"] == "rejected"]
        self.assertEqual(len(rejected), 2)
        self.assertTrue(all(r["scope"] == "host_error" for r in rejected))
        for r in records:
            if r not in rejected:
                self.assertEqual((r["scope"], r["verdict"]), ("clean", r["expected"]))
