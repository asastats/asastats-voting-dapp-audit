# V11: The boundary that keeps totals correct has no unit test

**Info** · fixed · `dapp/contract.py` `set_final` · checks: `mutate.py`,
`test_why_the_end_round_boundary_matters`

> **Status 2026-12-24: fixed.** A unit test covers the boundary, and two of the three harmless limits have tests too.

`set_final` requires `round > end_round`. If that became `>=`, a vote could arrive
after the seat had been weighed. `vote` clears the ballot without touching the
totals, so **the seat would count twice**: once for each option.

The contract is right today. But changing that `>` to `>=` breaks no unit test, which
is why it's worth one: call `set_final` in the end round itself and expect a refusal.

Three other changes also went unnoticed, all harmless: the limits of 8 options and
1,000 for the threshold's denominator aren't tested at their edge, and a tie's order
can't affect the result.
