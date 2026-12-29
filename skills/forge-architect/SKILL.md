---
name: forge-architect
description: Choose system boundaries, data shapes and ownership when designing a feature or changing a shared rule.
---

# Decide where behavior belongs

Trace one real journey from the user's decision through the public interface, state change and downstream effect. Cite the code that owns the rule today. If nobody owns it, show the competing paths.

Check the goal and applicable project principles before choosing. If an option improves a subsystem, explain what the user would actually gain and what could regress. For a genuine choice, compare two plausible designs, including reuse where viable. Sketch only the contracts that differ. Compare ownership of mutable state, what each caller must know, failure recovery and cost of reversal. Prefer a single operation that enforces the invariant at its source. Test the fit against another caller before generalizing.

Recommend one approach and name the tradeoff that could reverse it. Identify the smallest reversible slice and what to observe with the engineer. If callers keep compensating for the same omission, revisit the operation. Leave a consequential policy decision with its owner. Record a durable reason in the existing plan only when writing is in scope.

If a costly failure depends on ordering or retries, name the invariant and the assumption a model could challenge. Prefer a direct failing check when it settles the question. Recommend formal work only when the extra assurance would affect a decision. Activation remains explicit.

## Test the proposed boundary

Start with one process and local state when they meet the constraints. Name the failure, privacy, scaling or ownership requirement that earns another service, cache or background process. A useful module hides a decision behind an operation. If a caller must reproduce its sequencing, move the rule inward.

For correlated flags or missing values read `.forge/principles/domain.md`. For external input or multiple trust zones use `.forge/principles/boundaries.md`. For retried writes use `.forge/principles/retries.md`. Follow one value through a normal action and a failed or interrupted action. Distinguish where bytes live, where they are processed and who can authorize the effect. Label unbuilt designs as proposals.
