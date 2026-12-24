# V7: Deleting the app ends every session and strands its ALGO

**Low** · fixed · `dapp/contract.py` · attack:
`test_weakness_V7_delete_loses_the_record_and_the_algo`

> **Status 2026-12-24: fixed.** The contract has no `delete_application` any more. The project decided to keep updates.
>
> **Corrected 2026-12-24.** This finding first said that past sessions and ballots become unreachable. They can still be
> read from a node: tried with the audited contract on a private one, where a new vote was refused.

## What
`delete_application` checks only that the sender is the admin. Afterwards nobody can
vote, no session can be finished, and the application's ALGO (5 on mainnet) stays in an
account with no program to move it. One mistaken call is enough. Past sessions and
ballots can still be read from a node, but no longer by a contract.

`update_application` is as open. It's the stronger power ([V2](V2-tally-agrees.md)),
but a useful one while the dApp is young.

## Fix
In the real app, leave `delete_application` out. For updates, decide and tell the
DAO which of these it's getting: a multisig admin, updates refused while a session is
running, or no updates at all. The last is the strongest; a bug then needs a new app.
