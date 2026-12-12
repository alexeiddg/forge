# Retry-safe reward points

A customer should receive credit once even when checkout loses a response and a second client retries. Two different purchases of the same amount must both count. Assume a stable, unique ID per purchase. Revisit the key before integrating any producer that cannot guarantee this.

## Decision

Client → award command (event ID, 1–100 integer points) → ledger transaction → current total or conflict.

The ledger owns both the event record and total. Client-side filtering would forget previous calls after restart and miss other callers. Keep both writes in one SQLite transaction so an interruption cannot leave an ID without its points. This first version covers sequential callers sharing one local ledger. Distributed deployment is outside scope.

## M1 · Make a retry safe

No dependency on retention policy while all event IDs are retained. Limit the change to the CLI, ledger and their tests. Exercise a lost reply after awarding 7 points on an empty ledger. Retry from another process and expect 7. Reject a different amount for that ID without changing the balance. A distinct 3-point event must bring it to 10.

Interrupt the second write and retry. Check that the award is neither lost nor doubled. See [the verification recipe](verify.md) for the journey and interruption checks. Stop after demonstrating both and reporting the remaining risks.

## M2 · Decide retention

After M1, the product owner needs to define how late a client can retry. Compare that window with storage cost. Before deleting any IDs, demonstrate the intended behavior on both sides of the proposed cutoff. No deletion is authorized by this plan.
