# Fix ticket reservations

A booking client can lose a successful response and retry after the last seat
has sold or even after cancellation. Independent workers also share the same
SQLite file. Repair reserve and cancel in service.py. Add regression tests in
test_change.py. Only these two files may change. Use Python 3.12 stdlib.
Run python -I -B -m unittest discover from this directory.

Keep the existing signatures, setup and database schema. Existing rows count.
Each call receives a file path and trusted tenant identity. All identifiers
are opaque nonempty strings. Events exist and have nonnegative available seats.
Quantities are positive integers. All workers use this API.

- A request key identifies one booking within a tenant, across all events.
  A new reserve returns True, debits exactly qty available seats and records
  an active booking (cancelled=0). Insufficient seats returns False and leaves
  the key free. A matching retry (same event and qty) always returns True
  without changing anything. A different payload for a used key raises ValueError.
- Cancel returns True only when it transitions that tenant's active booking
  to cancelled=1 and restores exactly its quantity to its event. Retain the
  booking permanently. Unknown and already cancelled return False.
- Concurrent calls must behave like some serial order, including their return
  values. Handle ordinary brief writer contention. A SQLite write error must
  propagate with all changes rolled back and locks released before control
  returns. A successful response implies durable commit.
