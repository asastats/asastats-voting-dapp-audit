# V6: Nothing sets a shortest vote or review, or makes the admin finish

**Low** · open · `dapp/contract.py` · attacks: `test_weakness_V6_*`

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
