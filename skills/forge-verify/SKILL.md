---
name: forge-verify
description: Build, run or refresh project-specific verification drivers, feature maps and reproducible checks.
---

# Make an observable claim repeatable

Match the symptom and input in `.forge/verify.md` or the project's existing runbook. Check the source of the expected effect independently. For activated SDD or formal work use the corresponding `.forge/sdd.md` or `.forge/formal.md`. For a new or stale journey see [create and maintain a driver](references/driver.md) and `.forge/bootstrap.md`. For choosing the method see [evidence by risk](references/evidence.md).

Preview `python3 .forge/forge.py run NAME` when registered. Inspect arguments, scripts, environment and effects. Use `--execute` only when allowed. The runner inherits permissions. Use `--record` only for authorized local metadata. Existing project commands work too.

Compare the observed effect with the agreed project outcome. Label any proxy that leaves that outcome unmeasured. Inspect assertions, skips, artifacts and cleanup. Report driver readiness separately from the observed product result. Cite evidence, revision, failures and remaining unknowns. A working driver can reveal a failing product. An absent dependency cannot prove a pass. For recurring errors see `.forge/principles/enforcement.md`.
