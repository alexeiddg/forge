# From an idea to the first working change

Start where the engineer is. Asking for a discussion, a plan or implementation grants different scope. A clear small task needs no master plan.

## Discover the outcome together

Read the supplied requirements, relevant project evidence and existing decisions first. Restate who has which problem, why it matters and what a better result would look like. Walk through a concrete success and a failure with the engineer. Distinguish requirements from a proposed solution, assumptions and exclusions. Don't invent targets.

In a conversation, ask the highest-impact unanswered question first. Explain what the answer changes and offer a recommendation with its cost. Wait for the answer before settling that choice. Reuse answers across turns. For a requested one-pass draft, label open choices and isolate dependent work. Investigate technical unknowns directly when allowed. A cheap experiment may settle more than another document.

## Sketch the system

Use [design](design.md) for real alternatives. Draw a compact flow from actor through interfaces and state owners to observable result, including the failure path. Identify the key data shape, invariant, shared writers and external dependencies. In a new project mark proposed boundaries as proposals. For migrations compare old and new behavior on the same inputs and name any intentional differences.

Explain the tradeoff in product terms. Invite correction before committing to consequential choices in a design conversation. Carry the reason and what would change it forward. If only discussion was requested, stay in chat.

## Write one living master plan

When asked to create the plan, author it from the conversation. Use the project's existing format and location. If none exists, use `master-plan.md` at the project root. Resolve competing plans or a stale pointer before writing. Preserve unrelated work. Aim for a few paragraphs and a short milestone list. Link detail already captured elsewhere. For a draft in chat, skip file and config changes.

- Open with the outcome, concrete acceptance example, constraints and non-goals. Link existing sources when useful.
- Include the chosen system flow, ownership, critical tradeoff and unresolved decisions with their impact.
- Order independently verifiable milestones by dependency. Name the observable change and evidence for each. Keep later work coarse.
- Make M1 assignable to a fresh session. Specify its boundary, prerequisites, one end-to-end behavior, a failure or neighbor, how to check both, and when to stop. Include baselines or rollback where risk warrants. Label proposed checks as unrun.
- Identify the next decision or assignment. Never turn the roadmap into permission to execute it.

After saving a new plan, link it with `python3 .handoff/handoff.py plan master-plan.md` using the actual relative path. Check the returned pointer. Use `--replace` only for an intentional switch. Keep one source of truth. For plan-only work report the path, recommendation, open choices and first assignment, then stop.

## Deliver and learn

If implementation was also requested, proceed with the assigned milestone once its blocking decisions are settled. Start with a baseline or a small example that can fail. Build the smallest useful path through the real interface. Check success and failure, inspect effects and review the diff against the design. For a new project, register the first repeatable check using the project’s `.handoff/bootstrap.md` when setup is in scope.

If evidence contradicts the plan, explain the mismatch and revisit the affected decision before dependent work. When authorized, update only the affected plan entries with what was verified, what changed and what remains open. Otherwise hand back the proposed revision. Leave evidence, limits and the next decision for the engineer.
