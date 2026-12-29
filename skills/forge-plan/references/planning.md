# From an idea to a working change

In a conversation, wait for the answer before settling a consequential choice. Reuse answers across turns. Keep chat-only drafts in the conversation.

For consequential decisions reuse the relevant accepted principle and success measure from the existing plan or linked record. If missing, use forge-project-goals for a disputed measure, forge-design-principles for recurring tradeoffs or forge-empirical-research for an uncertain benefit. Skip settled questions. Keep findings alongside the affected decision, with their limits.

## Sketch the system

Use the sibling forge-architect skill for a consequential choice between alternatives. Draw a compact flow from actor through interfaces and state owners to observable result, including the failure path. Identify the key data shape, invariant, shared writers and external dependencies. In a new project mark proposed boundaries as proposals. For migrations compare old and new behavior on the same inputs and name any intentional differences.

Explain the tradeoff in product terms. Invite correction before committing to consequential choices in a design conversation. Carry the reason and what would change it forward. If only discussion was requested, stay in chat.

## Write one living master plan

When asked to create the plan, author it from the conversation. Use the project's existing format and location. If none exists, use `master-plan.md` at the project root. Resolve competing plans or a stale pointer before writing. Preserve unrelated work. Aim for a few paragraphs and a short milestone list. Link detail already captured elsewhere. For a draft in chat, skip file and config changes.

- Open with the outcome, concrete acceptance example, constraints and non-goals. Link existing sources when useful.
- Include the chosen system flow, ownership, critical tradeoff and unresolved decisions with their impact.
- Order independently verifiable milestones by dependency. Name the observable change and evidence for each. Keep later work coarse.
- Make M1 assignable to a fresh session. Specify its boundary, prerequisites, one end-to-end behavior, a failure or neighbor, how to check both, and when to stop. Include baselines or rollback where risk warrants. Label proposed checks as unrun.
- For consequential changes name the invariant beside the milestone. Say what must stay true for the user, which operation enforces it and which other caller or retry could violate it. Link the enforcing check or label the gap.
- Identify the next decision and owner. Never turn the roadmap into permission to execute it.

After saving a new plan, link it with `python3 .forge/forge.py plan master-plan.md` using the actual relative path. Check the returned pointer. Use `--replace` only for an intentional switch. Keep one source of truth. For plan-only work report the path, recommendation, open choices and first assignment, then stop.

## Deliver and learn

If implementation was also requested, proceed with the assigned milestone once its blocking decisions are settled. Start with a baseline or a small example that can fail. Build the smallest useful path through the real interface. Check success and failure, inspect effects and review the diff against the design. For a new project, register the first repeatable check using the project’s `.forge/bootstrap.md` when setup is in scope.

Before building on a completed milestone, inspect the evidence for its exit condition. A passing local example may leave deployment or business acceptance open. If the inputs, scope or result changed, recheck the affected claim and revisit dependent decisions.

When authorized, replace the proposed check in the existing milestone with a short result. Include what was exercised, on which revision or fixture, the observed effect, a reproducible check ID or durable artifact link and remaining gaps. Distinguish passed, failed, blocked and unrun checks. Keep the next decision with its owner. A fresh clone should make sense without local logs. Otherwise hand back the proposed edit.
