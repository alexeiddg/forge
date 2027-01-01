import unittest

from ratios import report


class TrialReport(unittest.TestCase):
    def test_repricing_preserves_paired_quality_and_time(self):
        equal, standard = report(1), report(4)
        for key in (
            "sol",
            "strength_full",
            "strength_behavior",
            "fresh_sol",
            "fresh_discovery",
            "batch_sol",
            "batch_replication",
            "lead_discovery",
            "discovery",
            "wording",
            "xhigh",
        ):
            a, b = equal[key], standard[key]
            self.assertEqual(a["acceptance"], b["acceptance"])
            self.assertEqual(
                a["change_pct"]["seconds_per_attempt"], b["change_pct"]["seconds_per_attempt"]
            )
        self.assertFalse(standard["strength_behavior"]["quality_blocked"])
        full = standard["strength_full"]
        self.assertTrue(full["quality_blocked"])
        self.assertEqual((full["wins"], full["losses"], full["both_fail"]), (6, 0, 3))
        self.assertTrue(standard["lead_discovery"]["quality_blocked"])
        self.assertTrue(standard["batch_sol"]["quality_blocked"])
        self.assertLess(
            standard["sol"]["change_pct"]["cost_per_attempt"],
            equal["sol"]["change_pct"]["cost_per_attempt"],
        )
