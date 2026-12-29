---
name: forge-verify
description: Create, run or repair project checks, verification drivers and evidence gates.
---

# Make an observable claim repeatable

Match the symptom and input in `.forge/verify.md` or the project's existing runbook. Check the source of the expected effect independently. For activated SDD or formal work use the corresponding `.forge/sdd.md` or `.forge/formal.md`. For a new or stale journey see [create and maintain a driver](references/driver.md) and `.forge/bootstrap.md`. For choosing the method see [evidence by risk](references/evidence.md).

If `.forge/gate.json` exists, preview `python3 .forge/forge.py gate`. After review use `gate --execute` for fresh required cases. `gate --status` compares declared inputs only. For setup and limits see `.forge/bootstrap.md`.

Preview `python3 .forge/forge.py run NAME` when registered. Inspect arguments, scripts, environment and effects. Use `--execute` only when allowed. The runner inherits permissions. Use `--record` only for authorized local metadata. Existing project commands work too.

For a changed trust boundary, shared write or operational limit, compare required cases against the actual risks. Use the forge skill’s `references/risks.md` if needed. A passing gate can omit an important case.

Compare the observed effect with the agreed project outcome. Label any proxy that leaves that outcome unmeasured. Inspect assertions, skips, artifacts and cleanup. Report driver readiness separately from the observed product result. Cite evidence, revision, failures and remaining unknowns. A working driver can reveal a failing product. An absent dependency cannot prove a pass. For recurring errors see `.forge/principles/enforcement.md`.
