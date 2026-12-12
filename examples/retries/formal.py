"""Check one key, a fixed valid award and unbounded mathematical totals."""

from z3 import Bool, BoolVal, If, Ints, Not, Or, Solver, sat, unsat

other, delta, total = Ints("other delta total")
seen, interrupted = Bool("seen"), Bool("interrupted")


def check(label, expected, *conditions):
    solver = Solver()
    solver.set(timeout=5000)
    solver.add(other >= 0, delta >= 1, delta <= 100, *conditions)
    result = solver.check()
    print(label, result)
    if result != expected:
        raise SystemExit(1)
    if result == sat:
        print("counterexample", solver.model())


# A lost reply after commit must not change the total on redelivery.
once = total + If(seen, 0, delta)
for label, recorded, want in [
    ("durable", True, unsat),
    ("lost-key mutant", False, sat),
]:
    twice = once + If(BoolVal(recorded), 0, delta)
    check(label, want, total >= 0, twice != once)


# Other keys contribute a fixed amount. Start with this event absent.
def consistent(amount, recorded):
    return amount == other + If(recorded, delta, 0)


check("base", unsat, Not(consistent(other, False)))
# From any consistent state, consider success or an interruption between writes.
# The accounting invariant is inductive only if both writes roll back together.
next_total = total + If(Or(seen, interrupted), 0, delta)
atomic_seen = Or(seen, Not(interrupted))
check("atomic step", unsat, consistent(total, seen), Not(consistent(next_total, atomic_seen)))

# A separately committed event survives an aborted total update. Retry skips it.
split_seen = BoolVal(True)
retried = next_total + If(split_seen, 0, delta)
check(
    "split transaction mutant",
    sat,
    other == 0,
    delta == 7,
    Not(seen),
    consistent(total, seen),
    Not(consistent(next_total, split_seen)),
    retried != other + delta,
)
