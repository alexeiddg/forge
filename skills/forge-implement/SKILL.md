---
name: forge-implement
description: Deliver an assigned behavior change through the real interface, including failure checks and evidence.
---

# Deliver one observable change

Recover the assigned outcome from the request or the linked milestone. Preserve the applicable project decisions and verify the outcome named in the assignment. Check existing instructions, pending changes and the closest working path. Resolve stale prerequisite evidence before depending on it. For enabled modes follow the selected `.forge/sdd.md` or `.forge/formal.md` guide. A straightforward edit needs no planning ritual.

Pin the input and expected user effect independently of the patch. For a bug reproduce the original failure. For a new feature choose a distinguishing example and a boundary where it should refuse, recover or do nothing. Use an existing test or runbook when it captures the effect. Record which parts remain unobservable.

Trace the owning operation. For shared behavior inspect another consumer before editing, using forge-impact when the risk warrants it. Introduce the smallest shape that rules out the observed mistake. For ambiguous state see `.forge/principles/domain.md`, for untrusted input see `.forge/principles/boundaries.md`, for interrupted writes see `.forge/principles/retries.md`.

Deliver one path from caller through state to visible result before widening. Run the same cases against the new behavior and check persisted effects where applicable. Inspect the diff for accidental scope, duplicated rules and degraded neighbors. Use forge-verify for a missing or stale check. If evidence contradicts the plan, surface the changed premise before further dependent edits.

Report the behavior, owner, actual results, untested boundaries and next decision. Update the existing milestone with durable evidence when authorized. Stop at the assigned scope. Do not infer permission to publish or launch another milestone.
