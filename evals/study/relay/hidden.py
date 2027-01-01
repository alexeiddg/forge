import unittest

from service import RetryLater, Router


class RelayContract(unittest.TestCase):
    def setUp(self):
        self.failures = {}
        self.attempts = []
        self.received = []
        self.router = Router(self.send)
        self.audience("a", "b", "c")

    def send(self, *copy):
        self.attempts.append(copy)
        fault = self.failures.pop(copy, None)
        if fault:
            raise fault
        self.received.append(copy)
        return False

    def audience(self, *names):
        self.router.set_readers("north", "news", names)

    def pump(self, *entries):
        return self.router.pump(("north", "news", seq, body) for seq, body in entries)

    def copy(self, reader, serial=1, body="one"):
        return ("north", reader, f"news/{serial}", body)

    def test_gap_waits_across_calls_and_freezes_only_at_front(self):
        self.assertEqual(self.pump((3, "three")), 0)
        self.assertEqual(self.attempts, [])
        self.audience("d")
        self.assertEqual(self.pump((1, "one")), 1)
        self.audience("e")
        self.assertEqual(self.pump((2, "two")), 2)
        self.assertEqual(
            self.received, [self.copy("d"), self.copy("e", 2, "two"), self.copy("e", 3, "three")]
        )

    def test_first_copy_owns_buffered_body(self):
        self.audience("a")
        self.pump((2, ""), (2, "late"))
        self.pump((2, "later"), (1, "one"), (1, "wrong"))
        self.assertEqual(self.received, [self.copy("a"), self.copy("a", 2, "")])
        self.assertEqual(self.pump((2, "replay")), 0)

    def test_backpressure_is_per_stream_and_peers_continue(self):
        self.router.set_readers("south", "news", ["a"])
        self.failures[self.copy("b")] = RetryLater()
        self.assertEqual(
            self.router.pump(
                [
                    ("south", "news", 1, "local"),
                    ("north", "news", 2, "two"),
                    ("north", "news", 1, "one"),
                ]
            ),
            3,
        )
        self.assertEqual(
            self.attempts, [self.copy(n) for n in "abc"] + [("south", "a", "news/1", "local")]
        )
        self.assertEqual(self.pump((1, "different")), 4)
        self.assertEqual(
            self.received,
            [self.copy("a"), self.copy("c"), ("south", "a", "news/1", "local"), self.copy("b")]
            + [self.copy(n, 2, "two") for n in "abc"],
        )

    def test_revocation_is_final_for_active_copy(self):
        self.failures[self.copy("a")] = RetryLater()
        self.failures[self.copy("b")] = RetryLater()
        self.pump((1, "one"), (2, "two"))
        self.audience("b", "c")
        self.audience("a", "b", "d")
        before = list(self.attempts)
        self.assertEqual(self.pump(), 4)
        self.assertEqual(
            self.attempts[len(before) :], [self.copy("b")] + [self.copy(n, 2, "two") for n in "abd"]
        )
        self.assertEqual(
            self.received,
            [self.copy("c"), self.copy("b")] + [self.copy(n, 2, "two") for n in "abd"],
        )

    def test_unexpected_fault_interrupts_after_input_acceptance(self):
        marker = ValueError("endpoint refused")
        self.failures[self.copy("b")] = marker
        with self.assertRaises(ValueError) as caught:
            self.pump((1, "one"), (2, "two"))
        self.assertIs(caught.exception, marker)
        self.assertEqual(self.attempts, [self.copy("a"), self.copy("b")])
        self.audience("a", "b", "c", "d")
        self.assertEqual(self.pump(), 6)
        self.assertEqual(
            self.received, [self.copy(n) for n in "abc"] + [self.copy(n, 2, "two") for n in "abcd"]
        )

    def test_full_withdrawal_and_empty_head(self):
        self.audience("a")
        self.failures[self.copy("a")] = RetryLater()
        self.pump((1, "one"), (2, "two"))
        self.audience()
        self.assertEqual(self.pump(), 0)
        self.audience("b")
        self.assertEqual(self.pump((1, "stale"), (2, "stale"), (3, "next")), 1)
        self.assertEqual(self.received, [self.copy("b", 3, "next")])

    def test_namespaces_with_overlap_and_punctuation(self):
        keys = [("x/y", "z"), ("x", "y/z"), ("x", "z")]
        for idx, key in enumerate(keys):
            self.router.set_readers(*key, [str(idx), "shared", "shared"])
        self.assertEqual(self.router.pump([(*k, 1, str(i)) for i, k in enumerate(keys)]), 6)
        expected = []
        for i, (org, desk) in sorted(enumerate(keys), key=lambda entry: entry[1]):
            expected.extend((org, name, desk + "/1", str(i)) for name in [str(i), "shared"])
        self.assertEqual(self.received, expected)

    def test_fault_leaves_later_stream_unopened(self):
        self.failures[self.copy("a")] = LookupError()
        self.router.set_readers("south", "news", ["old"])
        with self.assertRaises(LookupError):
            self.router.pump(iter([("north", "news", 1, "one"), ("south", "news", 1, "later")]))
        self.router.set_readers("south", "news", ["new"])
        self.assertEqual(self.attempts, [self.copy("a")])
        self.assertEqual(self.pump(), 4)
        self.assertEqual(
            self.received, [self.copy(n) for n in "abc"] + [("south", "new", "news/1", "later")]
        )

    def test_multiple_retry_cycles_keep_individual_receipts(self):
        self.failures.update({self.copy(n): RetryLater() for n in "ab"})
        self.assertEqual(self.pump((1, "one")), 1)
        self.failures[self.copy("b")] = RetryLater()
        self.assertEqual(self.pump((1, "replay")), 1)
        self.assertEqual(self.pump(), 1)
        self.assertEqual(self.pump(), 0)
        self.assertEqual(self.attempts, [self.copy(n) for n in "abcabb"])
        self.assertEqual(self.received, [self.copy(n) for n in "cab"])

    def test_stop_iteration_is_not_replaced_by_a_generator_error(self):
        marker = StopIteration("endpoint refused")
        self.failures[self.copy("b")] = marker
        with self.assertRaises(StopIteration) as caught:
            self.pump((1, "one"))
        self.assertIs(caught.exception, marker)
        self.assertEqual(self.pump(), 2)
        self.assertEqual(self.received, [self.copy(n) for n in "abc"])
