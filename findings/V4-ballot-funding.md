# V4: When the application runs out of ALGO, late voters are turned away

**Low** · fixed · attack: `test_weakness_V4_an_empty_account_turns_voters_away`

> **Status 2026-12-24: fixed.** `sessions create` refuses while the application can't pay for every seat's ballot, and
> says how much to send. The contract itself is unchanged, so the attack still works on an
> application that was never funded.

## What
The application's account pays for each ballot box, 0.0293 ALGO, and 0.0845 for each
session. Nothing is ever paid back. `create_session` doesn't check that enough is
left, so voting starts and then fails for whoever votes last.

On mainnet (2026-12-10) the account can pay for **164 ballots**, enough for this
session's 139 seats. If all of them vote, the next session has money for **22**.

## Why it matters
Turning voters away by the order they arrive skews a vote. It's Low because anyone
can repair it on the spot by sending ALGO to the application's account.

## Fix
Have `sessions create` refuse when the balance is below
`0.0845 + 0.0293 × seats with votes`, and print how much to send.
