# Deliver one reviewable change

Use [assignment](assignment.md) for unresolved milestone context. Identify the user outcome and the operation that owns it. Prefer an existing primitive over duplicating a rule across callers. Check affected consumers when the contract changes. Keep incidental cleanup separate.

Target a plausible wrong implementation. Where a decision depends on several fields, vary each decisive field alone with the others valid. For aggregation, try a contribution fully contained in another as well as one that extends it. Assert the final effect from the contract, including what must stay unchanged. Reuse fixtures or a small table. For a port compare the same example at the original and new final outputs. Check relevant failure effects and explain intentional differences. Reuse the original inventory.

Before editing, check the existing proof and test discovery. Reuse verified exploration. Group related fixes at one owner, choose the smallest discriminating check and agree what would refute the approach. For an open-ended claim, prefer enforcing the invariant where the effect happens. Escalate an unprovable requirement before building a broad detector.

Use [risk checks](risks.md) for affected boundaries. Inspect the actual diff against the project’s constraints, including failure and recovery paths. During implementation, handle each confirmed in-scope defect without waiting for a separate audit or test request.

1. Identify the violated rule and an observable outcome. Add or strengthen a lasting regression at the real boundary. Reproduce it safely on the old behavior or an isolated representative fault when practical. A setup error does not count. For consequential fixes report the observed failure before repair, outcome after repair and a valid neighbor. Identify any missing observation.
2. Fix the responsible primitive. Check other callers, duplicated patterns and configuration for the same cause. Keep unrelated findings separate.
3. Rerun the regression and affected checks. Re-audit the resulting diff against the original failure, neighboring behavior and project decisions. Collect related findings together. Stop if scope expands or the same approach fails again. Never weaken live controls, assertions or policy to pass.
4. If a check cannot run, evidence is missing or a material finding remains, report it as open with the smallest next step. Keep mandatory cases in the project suite and, when authorized, its gate. Do not claim complete coverage.

Use fast checks while editing. Run required project checks on the combined candidate when authorized. Reuse current machine evidence at handoff. Independently review consequential changes under project policy. Check rendered outputs and published claims against their sources when relevant. Use forge-verify for gate setup or uncertain evidence. Fix in-scope failures and rerun affected checks. Stop blind retries when the same failure persists. Report observed results and unresolved risks. For recurring gaps see `.forge/principles/enforcement.md`. A passing check grants no release authority.
