---
name: forge-investigate
description: Diagnose an unexplained failure, regression or performance issue by testing competing causes.
---

# Find the first wrong transition

Reproduce the reported symptom at the affected interface. Pin the input, state, version and expected result. Separate setup or driver faults from product behavior. If blocked, state what you observed and the missing condition.

Follow the path backward to the earliest divergence. Find two explanations that predict different observations. Run the cheapest discriminating probe, then narrow the search. Use a known-good revision or input if available. If two fixes fail the same check, isolate and test their shared assumption before another patch.

Distinguish a valid state the caller must handle from an invalid state created upstream. If authorized, fix the owner, discard unsupported experiments of your own and replay the original failure and a neighboring case. Leave a focused regression when appropriate. Report the causal chain, contrary evidence and remaining uncertainty. A workaround alone leaves the cause open.

For timing, resource or intermittent failures use [runtime investigation](references/runtime.md). For recurring exceptions consider `.forge/principles/enforcement.md` after establishing causality. Diagnosis alone grants no edits.
