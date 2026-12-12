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
4. Replace the draft in `.handoff/verify.md` with a compact recipe, or point to an existing runbook and record only the gap. Record the component and working directory, prerequisite and readiness probe, exact safe command, one feature with entry point and expected effect, cleanup, evidence location, last tested revision and relevant dirty inputs. Keep fields brief. If checks exist, link them rather than restating their logic.
5. Rerun the written recipe verbatim from a clean test state. Label the recipe **exercised**, **draft** or **blocked** separately from the product result **pass**, **fail** or **unknown**. A repeatable product failure can establish that the recipe works. A missing dependency proves neither. Report what remains outside coverage. Never manufacture a pass or silently repair a failing application during setup.

On refresh compare the changed manifest, command, fixture or affected path with its recorded source. Distinguish stale instructions, broken driver and product regression. Recheck affected paths and preserve unrelated team annotations. When a correction recurs, recommend the smallest type, boundary, lint or regression check that would catch it. Demonstrate a known bad case and a valid neighbor when implementing that fix is separately authorized.
