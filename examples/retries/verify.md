# Reward points

## Quality requirements

One credit per purchase even after interruption or retry. Reject conflicting reuse without changing the balance. Keep receipt IDs out of diagnostics. See PLAN.md for the assumed scope of identifiers.

## Journeys

“Points doubled after retry” → lost response after commit. See PLAN.md M1. Run `journey` in the project root. One temporary database per journey. Expect no response, then 7 on retry, rejection of a conflicting amount and 10 after a second award. Inspect the assertion and process exits. Files are cleaned by the test.

The ledger accepts a 40-character ID. It must count both “ab” and “a-b” even for identical amounts, then ignore an exact retry. The gate exercises this separately from the generated numeric IDs.

“For different event orders” → `schedules` compares SQLite with an independent dictionary after every step. Replay a failing seed in `test_points.py`. This models sequential operations. No distributed concurrency or real crash is covered.

“Retry succeeded but the balance is short” → `interruption` aborts the total update after the ledger attempts to write the event key. The retry arrives through the CLI on another connection. Expect seven points exactly once. A temporary SQLite trigger injects a statement failure. This exercises rollback under an exception. Power loss and distributed recovery remain untested.

`proof` uses optional Z3 to check the successful retry identity and the accounting invariant at initialization and after a model step. The total must equal the fixed contribution from other keys plus this award exactly when the key exists. One key, a fixed valid amount and sequential retries are modeled. The counterexample with zero prior points and an award of seven explores an interruption between separately committed writes. `acceptance.py` replays this design fault on a disposable code variant. Changing transaction defaults, persistence or retention requires reassessing the model. No SQL implementation, retention, integer overflow or deployment proof.

Receipt IDs stay out of CLI output on success and conflict. `test_diagnostic_visibility` looks for a synthetic marker in both output streams while checking the result and useful failure reason. `acceptance.py` exercises a harmless diagnostic and a deliberately disclosing one on disposable copies. Separate telemetry, process arguments, encoded forms and production logging remain outside this check.
