# Reward points

“Points doubled after retry” → lost response after commit. See PLAN.md M1. Run `journey` in the project root. One temporary database per journey. Expect no response, then 7 on retry, rejection of a conflicting amount and 10 after a second award. Inspect the assertion and process exits. Files are cleaned by the test.

“For different event orders” → `schedules` compares SQLite with an independent dictionary after every step. Replay a failing seed in `test_points.py`. This models sequential operations. No distributed concurrency or real crash is covered.

`proof` asks about a repeated valid event in an integer model with atomic persistent deduplication. Separate from the implementation checks. Optional Z3 dependency. No SQL, retention, integer overflow or deployment claim.
