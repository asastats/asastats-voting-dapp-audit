# V3: The review period does not bind what is sealed

**Medium** · fixed · `dapp/contract.py` `set_final`, `seal_final` · attack:
`test_weakness_V3_amounts_change_in_the_group_that_seals_them`

> **Status 2026-12-24: fixed.** `set_final` stores its round, and `seal_final` waits the shortest review after it:
> 30,000 rounds on mainnet, about a day. Attacks now: `test_refused_V3_*`.

## What
After voting, the amounts are published and governors have two days to object. The
contract enforces only that the seal waits for `seal_round`. `set_final` still works
then, so the amounts can change after the review. In the attack the reviewed amounts
make option 0 win; once the review is over, **one atomic group** changes an amount,
seals, and finalizes with option 1. It can't be undone.

## Why it matters
Governors reviewed numbers that weren't used. They could see it afterwards, because
the sealed hash wouldn't match the file they reviewed, but the result stands. It can
also happen innocently: a last-minute correction that nobody gets to look at.

## Fix
Make any write restart the clock: store the round of the last `set_final` in the
session, and let `seal_final` require a minimum number of rounds after it as well as
`seal_round`. This changes the session box, so it belongs in the new app.

Simply refusing `set_final` from `seal_round` on would be wrong: if the admin were
late, unweighed voters would block the seal for good.

Without a contract change, the tally can report a `set_final` at or after
`seal_round` as a problem.
