# V2: The tally agrees about things it did not check

**Medium** · fixed · `dapp/tally.py` · checks: `verify.py`,
`test_weakness_V2_a_program_update_is_invisible_to_the_tally`

> **Status 2026-12-24: fixed.** The tally reports another program, an update and a missing final file as problems.
> It compares wallets with the indexer and says how many amounts it could not check. A late
> write is a problem in the first app and a note in the new one, whose contract restarts the
> review ([V3](V3-review-not-binding.md)). Attack now: `test_refused_V2_the_tally_reports_a_program_update`.

## What
`python -m dapp.tally` is the check a governor can run without trusting the admin. It
ends with "Everything agrees" and exit status 0. It doesn't say that it never looked
at three things:

1. **The amounts.** It compares the ballot boxes with the admin's file. Whether the
   seats held those amounts isn't checked, and no note says so. That number usually
   decides the weight.
2. **The program.** The admin can update the app. In the attack, the admin swaps the
   program during voting, moves a governor's ballot from option 0 to option 1, logs
   a matching `Voted` event, and swaps the program back. Option 1 wins and **the
   tally reports no problem**.
3. **A missing final file.** For a sealed session without `--final`, it prints a
   note and still says everything agrees.

## Why it matters
The contract lets the admin do this by design, so the tally is the safeguard. The
swap is plainly visible on chain as an update transaction; nothing looks for it.

## Fix
In the tally:
- a `PROBLEM` if the on-chain program differs from the ARC-56 file's `byteCode`;
- a `PROBLEM` for any update of the app since the session was created;
- a `PROBLEM` for a sealed session tallied without `--final`;
- end with what was checked, for example: "Everything agrees with the published
  file. Whether the seats held these amounts was not checked."

The project already has a script that compares wallet holdings with the indexer
(used by hand for testnet session 4). Publishing it beside the tally would close
most of point 1, for seats whose ASASTATS are all in the wallet.
