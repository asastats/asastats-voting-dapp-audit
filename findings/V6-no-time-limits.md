# V6: Nothing sets a shortest vote or review, or makes the admin finish

**Low** · fixed in part · `dapp/contract.py` · attacks: `test_weakness_V6_*`

> **Status 2026-12-24: fixed in part.** The shortest voting (150,000 rounds, about 5 days) and review (30,000, about a day) are
> fixed at creation. There is no shortest notice before the start, and the project decided
> against a deadline for the admin: `test_weakness_V6_nothing_forces_the_admin_to_finish`
> still passes.

## What
- **No shortest length.** The contract accepts a session that starts in a few
  rounds, votes for two rounds and can be sealed in the next one. Seven days of voting
  and two of review are promises, not rules.
- **No deadline.** Only the admin can write amounts and seal. If the admin doesn't, the
  session stays open for ever, and nobody can tell a lost key from a result the admin
  doesn't like.

## Fix
Constants in the contract for the shortest notice, vote and review. They can't easily
cover tests that need short sessions, so make them creation arguments, fixed
afterwards.

For the deadline, publish one with each session; a permissionless "lapsed" status some
weeks after `seal_round` would put it on chain.
