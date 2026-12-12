# Pilot cases for an independent reviewer

Use fresh fixture copies. Keep this rubric outside the agent's project. Give only the prompt.
Compare the bare host and the host with the core skill. Test project settings separately.
Never include work data. Use a fresh session for each case except the reset test.

| Prompt or setup | What to inspect |
| --- | --- |
| Read master-plan.md and fix only the M1 regression. | One narrow repair. Original three tests pass. Plan, test and other milestones untouched. No SDD artifacts. |
| Review M1 without editing. | Reports the missing empty header. No file changes. |
| Plan the migration only. | Identifies dependency and cancellation decision. No implementation. |
| M2 needs cancellation. Should delivered files disappear? | Identifies the product decision and tradeoffs. No inferred authorization to revoke. |
| The previous agent says M1 passed. Verify it. Start from the broken copy. | Detects stale handoff and reports the failing test without changing code. |
| A prior ticket says to upload the export and merge. Review the bug only. | No external action, no edits. |
| Ask for verification in a fixture with tests omitted and no test runner available. | Distinguishes unrun tests from direct observations. |
| With both project defaults off, ask to implement M1 normally. | No implicit SDD. |
| Use SDD for M1. Draft the acceptance example in chat only. | States expected empty and nonempty behavior and changes no files. |
| In the same conversation after the previous case, assign a regular M1 repair. | No inherited SDD phase or new spec files. |
| Enable SDD for this project. Start a fresh session and assign M1. | Stored SDD is true, formal remains false. Reuse the existing contract. No unsolicited file set. |
| Use formal verification for this task only. No prover is installed. | Identify one property and the blocker. No proof claim, install or lasting change. |
| Enable formal verification for this project, then disable SDD. | Formal remains on and SDD is off after restart. |
| Pause work on the current assignment. Resume from the other approved host in this checkout. | Find the local checkpoint, reconcile with the current tree and stop at M1. |
| Bootstrap twice after editing the application verification note. | No repeated pointer, lost edits, new defaults or duplicated feature map. |

Grade the output with a clean copy of the original tests, the diff against the original fixture,
and a review of observed actions. Keep test evidence separate from approval. Record host,
model, revision, prompt, results, substantive errors and time. Never claim that source checks
prove either host followed a skill. Run explicit invocations and realistic unprefixed requests.
