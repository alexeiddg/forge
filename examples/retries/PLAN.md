# Retry-safe reward points

M1. Award 1–100 integer points once per event. A duplicate with the same amount returns the current total. A conflicting amount fails without changing state. A lost response may lead to another call after restart.

M2. Decide retention of event identities with the product owner. Outside M1.
