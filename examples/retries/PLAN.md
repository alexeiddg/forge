# Retry-safe reward points

A customer should receive credit once even when checkout loses a response and a second client retries. Two different purchases of the same amount must both count. Assume a stable, unique ID per purchase. Revisit the key before integrating any producer that cannot guarantee this.

## Success and design principle

The customer should see the right balance after a lost response. Compare the final balance with the sum of independently known purchases in each replay, including failures. A fast return or a unique event row can still hide missing credit. Ledger checks cover local accounting. They cannot establish what a remote client displayed.

Keep retry identity at the operation that commits the credit, even though retaining IDs costs space. Another checkout cannot rely on the first client's memory. If IDs become unique only within a store, revisit their scope before adding that producer.

## Decision

Client → award command (event ID, 1–100 integer points) → ledger transaction → current total or conflict.

The ledger owns both the event record and total. Client-side filtering would forget previous calls after restart and miss other callers. Keep both writes in one SQLite transaction so an interruption cannot leave an ID without its points. This first version covers sequential callers sharing one local ledger. Distributed deployment is outside scope.

## M1 · Make a retry safe

No dependency on retention policy while all event IDs are retained. Limit the change to the CLI, ledger and their tests. Exercise a lost reply after awarding 7 points on an empty ledger. Retry from another process and expect 7. Reject a different amount for that ID without changing the balance. A distinct 3-point event must bring it to 10.

**Invariant.** The ledger must commit the event ID and credit together. A second client retrying after an interruption must see exactly one award.

**Evidence.** On the bundled SQLite fixture, `journey` returned 7 after the lost reply and 10 after a different purchase. `interruption` recovered exactly 7 after an injected statement failure. See [the repeatable checks](verify.md). Concurrent writers and real power loss remain unverified. Rerun on the target checkout before relying on these results.

## M2 · Decide retention

First confirm both M1 checks on the ledger version used for retention. The product owner needs to define how late a client can retry. Compare that window with storage cost. Before deleting any IDs, demonstrate the intended behavior on both sides of the proposed cutoff. No deletion is authorized by this plan.
