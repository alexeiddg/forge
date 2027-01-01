---
name: forge-verify
description: Create, run or repair project checks, verification drivers and evidence gates.
---

# Verify the claim

Recover the project's quality requirements with `python3 .forge/forge.py quality`. Use the existing checks and runbook. When fixing a confirmed defect, keep a regression, rerun affected checks and re-audit the final diff against the violated requirement. A verification request alone grants no product edits. Choose [evidence by risk](references/evidence.md) for gaps. For a new or stale journey use [driver guidance](references/driver.md) and `.forge/bootstrap.md`.

For setup include a cheap registered startup check. Use project test discovery so future regression files run. In a disposable copy confirm a new failing case is detected and its valid counterpart passes. Test the contract across valid implementations.

Review commands and effects before authorized execution. The runner inherits permissions. Preview with `python3 .forge/forge.py run NAME` or `gate` when configured. Add `--execute` to run. Use `--record` for authorized local command metadata. Before relying on a previous gate, use `gate --status --strict` with the original extra case IDs. Reconcile changes to intent.

Inspect the actual effect, failures and skips. Distinguish driver readiness, test outcome, unverified risks and release approval. Keep enabled optional modes in scope. For a rollout, identify the project’s stop signal and recovery path when relevant. Never initiate deployment from a verification request.
