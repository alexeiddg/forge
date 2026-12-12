"""Two deliveries, one key. Integer totals and an atomic durable seen bit per key."""

from z3 import Bool, BoolVal, If, Ints, Solver, sat, unsat

initial, delta = Ints("initial delta")
seen = Bool("seen")


def transition(total, recorded, lose_key=False):
    return total + If(recorded, 0, delta), BoolVal(not lose_key)


for label, lose_key, want in [("durable", False, unsat), ("mutant", True, sat)]:
    once, stored = transition(initial, seen, lose_key)
    twice, _ = transition(once, stored, lose_key)
    solver = Solver()
    solver.set(timeout=5000)
    solver.add(initial >= 0, delta >= 1, delta <= 100, twice != once)
    result = solver.check()
    print(label, result)
    if result != want:
        raise SystemExit(1)
    if result == sat:
        print("counterexample", solver.model())
