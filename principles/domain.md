# Represent meaningful differences

Use a concrete example to ask which values change the next action. Absence, unknown, empty and zero may lead to different decisions. Collapse them only when the contract agrees. Distinguish an observation, a suggestion and a confirmed choice when each permits different actions.

When flags can contradict each other, list reachable states, allowed transitions and the actor allowed to move between them. Prefer a variant carrying just the required fields, a constrained constructor or a transition function over scattered guards. Keep unrelated dimensions independent. A plain value suffices where no invalid combination is possible.

Check persisted and older inputs before changing shape. A type assertion cannot validate bytes at runtime. Exercise the transition a second caller could previously bypass.
