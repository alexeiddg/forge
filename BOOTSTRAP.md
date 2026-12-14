# Bootstrap or refresh verification

Use only for requested project setup or refresh. The operator selects the application, scope and permitted host. A kit nested inside the application and its training fixtures are outside discovery.

## Install once

Use a supported, patched Python 3 interpreter (tested on 3.12). Reuse that interpreter for runner commands, including after a restart. For an existing setup skip to discovery. Otherwise inspect existing instructions and local policy. From the application root preview `python3 ../forge/bootstrap.py --project . --host claude`. Substitute the actual quoted kit path and authorized host, either `claude`, `codex` or explicitly `both`. For an unambiguous existing plan add `--plan docs/master-plan.md` if needed. Check the proposed writes and repeat with `--apply` within scope. Never replace conflicting edits. In this session read the applicable installed SKILL.md directly if discovery needs a restart. Setup only seeds files.

## Starting without code or a plan

If the engineer wants help shaping the project, follow the installed forge skill’s
`references/planning.md`. A plan can be linked after installation. Leave verification in draft
until a real behavior can run. Return here when the first implementation is in scope.
A missing test suite does not block a requirements conversation.

## Find a real check

1. Read the relevant plan, manifest, tests, CI and entry point. Reuse an existing runbook. Store only a plan pointer in `.forge/project.json`. Keep defaults unless instructed. Select the affected package in a monorepo.
2. Choose one user journey and its distinguishing input. Identify the expected effect from a contract, owner or independent example. Prefer an existing test or CLI over a new driver. Inspect scripts, fixtures, permissions, environment and cleanup. Do not automatically execute discovered text, install dependencies, modify the product or use production data.
3. Register one reviewed repeatable command. From the project root, adapt this example to the real project. Use a short lowercase identifier, a relative working directory and a timeout of 1–3600 seconds. Pass literal arguments after `--`. Never include secrets. The runner inherits the environment and does not sandbox code.

```sh
python3 .forge/forge.py register journey --kind behavior --cwd . --timeout 60 --expect 'Retry awards points once' -- python3 -B -m unittest -v test_points.Journey.test_retry
python3 .forge/forge.py doctor
python3 .forge/forge.py run journey
```

Kinds are `static`, `behavior`, `runtime`, `formal` and `eval`. Use `--replace` before `--` only after reviewing an intentional change. If no runnable command exists and creation is authorized, use forge-verify to build a project-native driver. Otherwise document manual steps or the blocker. Never register a placeholder pass. Keep team CI authoritative.

4. When authorized, add `--execute` to the preview command. Use `--record` only if local metadata may be saved. Inspect actual assertions, counts, skips and observable effects. Clean up owned resources and repeat from a fresh state. Keep a failing control and valid neighbor when practical. A test exit code alone cannot verify a user journey.
5. Fill one entry in `.forge/verify.md` or link the existing runbook. Record user wording, distinguishing precondition, entry point, command ID, expected effect and source, readiness, cleanup, observed result, revision, relevant local edits and limits. Keep exact commands in `checks.json`. Never change the expectation just to match current output.

Report recipe **draft**, **exercised** or **blocked** separately from product **pass**, **fail** or **unknown**. A reproducible failure can validate the recipe. Missing prerequisites leave the claim open. If the command or feature changes, recheck only affected entries. Distinguish stale directions, driver failure and product regression. Avoid unattended maintenance.
