# Simplify while preserving the contract

Name the concrete cost and the one structural improvement sought. Identify the public inputs, results, failure semantics and durable effects. Record a characterization example against the old operation first, including a boundary or real caller. If the current result looks wrong, separate the product question from the structural change.

Find all reachable clients, extension points, generated bindings, configuration, serialized values and any consumers outside the checkout. Check what can roll back independently. For an intentionally shared migration use forge-research for impact analysis. For repeated exceptions see `.forge/principles/enforcement.md`.

Move one decision behind a smaller interface. Migrate one real caller and compare behavior against the original. For a mechanical sweep prefer a symbol-aware or syntax-tree transform. Preview the diff, inspect exceptions and rerun for idempotence. Avoid touching unrelated formatting or generated output by hand.

For a confirmed defect within scope use the [regression and recheck steps](implement.md). If the diff touches sensitive boundaries, shared state or operational limits, run the relevant [risk checks](risks.md). Include required project checks and disclose gaps.

Remove the obsolete path when callers have migrated and compatibility permits it. For a consumer that cannot move yet, name the adapter's owner and removal condition. Check old data, observable side effects, error behavior and the neighboring caller again. Report the simplification achieved, residual uses, and the earliest reversible point. Stop if preserving the contract requires a new product decision.
