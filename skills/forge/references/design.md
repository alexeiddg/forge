# Decide where behavior belongs

Trace one real journey from the user's decision through the public interface, state change and downstream effect. Cite the code that owns the rule today. If nobody owns it, show the competing paths.

For a genuine choice, compare two plausible designs, including reuse where viable. Sketch only the contracts that differ. Compare ownership of mutable state, what each caller must know, failure recovery and cost of reversal. Prefer a single operation that enforces the invariant at its source. Test the fit against another caller before generalizing.

Recommend one approach and name the tradeoff that could reverse it. Identify the smallest reversible slice and what to observe with the engineer. If callers keep compensating for the same omission, revisit the operation. Leave a consequential policy decision with its owner. Record a durable reason in the existing plan only when writing is in scope.

If a costly failure depends on ordering or retries, name the invariant and the assumption a model could challenge. Prefer a direct failing check when it settles the question. Recommend formal work only when the extra assurance would affect a decision. Activation remains explicit.
