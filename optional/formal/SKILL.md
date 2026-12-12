---
name: formal
description: Reference for one selected formal verification property. Loaded through plan-task.
---

Identify a consequential invariant or liveness claim. Define the violation, assumptions, bounds,
fairness if relevant, state transitions and code locations. Ask which outcome is intended if unclear.
Use an existing trusted verifier and a project command where possible. A state model can explore
retry interleavings. A proof assistant can establish a stated theorem under audited assumptions.
If no suitable tool is available, give the candidate property, missing prerequisite and proposed
testable model. Report blocked. Never install software or substitute ordinary tests for a proof.

For authorized verification, map each atomic step to the implementation. Record exact command,
tool version, inputs, model and source revision. Check that a deliberately broken variant in
isolation exposes the expected violation when feasible. Preserve a counterexample or proof result.
Replay a counterexample against application code before declaring a product bug. Report unchecked
rules, timeouts, gaps, assumptions and scope. A model pass covers that model only.
If maintaining a check, compare covered code and assumptions with the last synchronized revision.
Retain the property unless an owner changed the promise. Never advance coverage after a blocked run.
Keep the check in the project's existing verification location and link it from verify.md when
in scope. No proof file or new dependency is required simply to enable the setting.
