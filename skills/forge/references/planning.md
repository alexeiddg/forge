# From an idea to a reviewable change

## Interview before deciding

For existing work, [resolve questions from evidence](assignment.md) before interviewing. Reuse settled answers and inspect the nearest real behavior. Ask one question at a time, starting with the uncertainty that could change what gets built. Wait for the engineer on consequential choices. In a requested draft label assumptions and continue around open questions. Keep discussion in chat.

For complex work, build a detailed behavioral brief in the existing plan or conversation. Identify the person, current fallback, desired improvement and a representative input. Walk through success, refusal or interruption, recovery and a limit. Distinguish hard constraints, preferences and non-goals. Who judges quality and what would they reject? For local products check where data is processed as well as stored. A brief does not activate SDD.

## Test the idea cheaply

For uncertain interactions use [a working mockup](prototype.md) before settling the design. For a service, rehearse one request, state transition, failure and retry with example values. Get feedback on the consequential fork. A proposed experience alone cannot establish feasibility.

Trace actor → interface → owner of the invariant → visible effect. Compare plausible boundaries and the cost of reversing them. Reuse accepted principles. For a contested tradeoff consult forge-principles. Record why the chosen approach serves the goal, what would reverse it and which decisions remain open. Label unbuilt behavior.

## One living plan

When asked to write, use the existing plan or create `master-plan.md` and link it with `python3 .forge/forge.py plan master-plan.md`. Resolve conflicting pointers first. Keep agreed examples and constraints once at the top. Reference the accepted prototype version when available. Preserve the decisions needed by a fresh clone even if a local file disappears.

Order milestones by dependency. Leave distant work coarse. Detail the next slice under a unique heading like `## T5 Retry a lost reply`.

- State one observable effect, its owner, invariant, dependencies and excluded work.
- Name the affected callers and smallest reversible change through the real interface. Separate incidental cleanup. If two parts can be accepted or reverted independently, split them.
- Pin a positive case, a counterexample, the check and its expected result. Mark unrun evidence. Define the stopping point, rollback and next decision owner.

A plan-only request ends here. When assigned, build one slice, observe it, inspect its diff and revisit the assumptions before widening. Persist actual results, limitations and the next decision only when authorized.

Keep coupled work on one thread. If explicitly asked to split, agree on the shared contract first. Give each independent session its own scope, worktree or disjoint files, acceptance case and checkpoint stream. Keep shared changes and an end-to-end integration check with the main thread. Reunite if the contract changes.

When evidence invalidates the premise, pause dependent work. Identify the first broken assumption and affected slices. Compare revising the slice with rebuilding a disposable experiment from what was learned. Preserve human edits, accepted examples and working checks. Get explicit permission before discarding work. Supersede only the affected decision and retest.
