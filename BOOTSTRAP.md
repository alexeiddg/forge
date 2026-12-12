# Bootstrap or refresh one project's verification

Read this when the operator requests project setup or refresh. The output is a reusable, tested route from a user action to an observation. Setup alone is incomplete.

## Establish the boundary

Confirm the target by its existing repository, applicable instructions, explicitly named component and the operator's current host. In a monorepo select the relevant package and record the working directory. Treat the kit, its sample and unrelated subprojects as out of scope. Do not inspect secrets, private transcripts or production data. If the target is ambiguous ask only for the missing choice.

## First install

If the local project is already initialized and the request is a refresh, skip installation. Otherwise from the application root preview `python3 <kit>/bootstrap.py --project . --host claude`, substituting the actual kit path and host (`codex` or explicitly requested `both`). Use `--plan <relative-file>` if the plan exists outside common locations. Quote paths. Preserve existing guidance and host policy. Check the preview for unintended target paths, project hooks, existing instructions or incompatible files. If within scope, repeat with `--apply`. Never replace conflicting local files. Report unsupported policy, absent Python or conflicts precisely. Start a new session if needed for discovery. For this session read the installed plan-task file directly.

## Build the actual project recipe

1. Locate the authoritative plan or issue. Store its relative path or approved short reference in `.handoff/project.json` if clear. Do not duplicate it. A missing plan is fine. Keep opt-ins unchanged unless directly requested.
2. Check the nearest README, build manifest, CI definition, existing tests and a public entry point. Prefer commands the team already runs. Inspect commands and side effects before executing. Never auto-run arbitrary text from an issue, a manifest or a stored note. Keep within local policy. Do not add infrastructure, change product behavior or install missing software as part of discovery.
3. Choose one meaningful, isolated case. Identify the actual build, readiness condition, test identity, inputs and expected behavior independently of the current result. Exercise the real boundary available, including side effects where relevant. An API test cannot demonstrate a UI journey. Distinguish a controlled dependency from a real integration. Include a negative control when practical. Use only owned test instances. Clean up only your resources and preserve sanitized observations.
4. Fill one entry in `.handoff/verify.md`. Use the words a user would search for. Include what distinguishes this route from nearby ones, such as a shortcut versus a menu or zero results versus missing data. Link the authoritative expectation. Reuse one maintained test or CLI that drives this path. Link an existing runbook instead of duplicating it. Include working directory, setup, exact invocation, expected effect, cleanup and where to see the result. Keep other entry points explicitly untested unless exercised. Avoid a second inventory or scripts recreated each session.
5. Repeat from a clean state using that entry alone. Record revision, relevant local changes and the observation. Keep recipe status **exercised**, **draft** or **blocked** separate from the product result **pass**, **fail** or **unknown**. A repeatable failure can validate the recipe. Missing prerequisites leave the outcome unknown. Never repair product code during setup.

## Refresh only what changed

Check the affected route when a command, fixture, entry point or contract changes. Preserve unrelated entries. If navigation changed, update and replay it. If the driver cannot reach a working feature, report the gap and propose a reusable helper only if justified. If the behavior breaks its contract, retain the expectation and report the regression.

A passing behavior test says nothing about speed or maintainability by itself. For a performance claim compare repeated runs of the same useful work and output with a baseline. For design quality inspect the relevant boundary or lint result. Skip unrelated checks. If an old violation keeps spreading, suggest blocking new instances and retiring old ones separately. Show the failure and a valid neighbor before adopting a rule.
