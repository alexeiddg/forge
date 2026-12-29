---
name: forge-principles
description: Choose architecture, ownership and durable design principles for competing constraints.
---

# Make a recurring choice predictable

For system boundaries or architecture options use [design](references/architect.md). For recurring choices continue here.

Start with a decision the engineer actually faces. Read the relevant goal, accepted decisions and the operation that would enforce the choice. Check one prior tradeoff or exception. A repeated pattern in code may be accidental. Distinguish an approved constraint, an agreed preference and a candidate inferred from evidence.

For a new principle, show the alternative it would rule out. Say when to prefer which behavior, whose outcome it protects, what cost we accept and what evidence would reopen the choice. Give the engineer one concrete decision to settle if the priority is unclear. For a requested draft mark the open choice. Use [engineering questions](references/choices.md) only when useful. They are prompts, never project policy.

Apply the candidate to a different case and a case where it should stop applying. If every option satisfies it, sharpen or drop it. If two principles conflict, respect binding constraints and surface the remaining tradeoff to its owner. A favorable experiment cannot waive a constraint.

For advice, answer in chat. When asked to persist, amend the existing decision record or the linked plan once. Preserve the reason and scope of any superseded choice. Link the enforcing operation or check when one exists. Keep application decisions outside installer-managed files. Do not turn an inferred preference into an accepted rule or edit the product during discovery.
