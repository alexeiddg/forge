# Deliver one observable change

For an existing milestone use [the assignment](assignment.md) once. Keep routine edits direct. Recover the user outcome, current diff, contract and owning operation. For shared rules trace another caller or writer and a downstream reader. Prefer the existing supported operation. If callers must duplicate a rule, move it to the owner or flag the wider change. For invalid states, external input or interrupted writes consult only the relevant `.forge/principles/` guide.

Before editing, choose the example that distinguishes success from a plausible wrong result. Reproduce bugs. For a migration, look up the affected behavior in the original inventory and source. Replay identical inputs through both interfaces. Check the final output and durable effects, including failure. Record agreed differences separately from gaps. Extend an inventory only for missing behavior in scope.

Build the smallest end-to-end change. Keep cleanup and independently reversible work separate. If evidence breaks the premise, pause dependent edits and surface the changed assumption.

## Verify without waiting for another prompt

Inspect the actual diff, including changed permissions, configuration and indirect consumers. For shared state, sensitive data, scale or operations use [risk checks](risks.md). For every material risk identify the control, the example that could expose its absence and the observed result or gap. Keep this in working context. A separate adversarial review is optional.

Add missing regression coverage in scope. Exercise the real path and a valid neighbor. Inspect assertions, side effects and skips. Run applicable project checks when authorized, including the configured gate via forge-verify. Compare the cases exercised with the risks even after a green result. Fix in-scope failures and rerun affected checks. For recurring findings see `.forge/principles/enforcement.md`.

Report the outcome, decisive evidence and remaining exposure. A required check that failed, was skipped or could not run leaves that claim unverified. Identify the next action and owner. Stop at the assignment. No release or subsequent task is implied.
