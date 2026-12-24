# Recorded output

Run 2026-12-24 against voting-dapp `3b1b951` and mainnet app `3822542875`. The output
for the code first audited is in this file at commit `0fe5f4f`.

## `./verify.py`

```
Access control
  PASS  seven entry points  [create_application, update_application, create_session, vote, set_final, seal_final, finalize]
  PASS  exactly four refuse anyone but the admin, before doing anything else  [create_session, seal_final, set_final, update_application]
  PASS  the admin is written only at creation  [__init__ and create_application]
  PASS  V7 the app cannot be deleted
  PASS  there is no way to change the admin
  PASS  a method with arguments runs only as NoOp
What the program can do
  PASS  one inner transaction, the votes_of call
  PASS  that call sets no receiver, amount, rekey or close  [ApplicationArgs, ApplicationID, Fee, TypeEnum]
  PASS  its fee is 0
  PASS  it reads no balance and no asset
  PASS  no box is ever deleted
  PASS  no local state
The compiled program
  PASS  a fresh compile equals the ARC-56 file's byteCode  [1394 bytes, sha256 79dcbebd925b3800219e9775ea7612164dfe90ac4320fcfcec92dc09b38f0d3c]
  PASS  and the hash the report names
Copies that have to agree
  PASS  Session layout: contract and scripts
  PASS  Session is 204 bytes
  PASS  Ballot layout: contract and scripts
  PASS  Ballot is 26 bytes
  PASS  MICRO, NOT_VOTED: contract and scripts
  PASS  Voted selector: program and tally
Findings, off-chain
  FIXED V2 the tally agrees without saying the amounts are unchecked
  FIXED V2 the tally misses an update
  FIXED V2 the tally misses another program
  FIXED V2 a sealed session tallied without its final file is no problem
  FIXED V9 a 429 from the indexer reads as 'voting hasn't ended'  [raised]
  FIXED V10 the read-only `show` loads the admin's key
  FIXED V10 the deploy has the node compile the program
  FIXED V10 CI compares the approval TEAL only
  FIXED V10 the README says nothing is deployed
PASS 20, FAIL 0, SKIP 0, OPEN 0, FIXED 9
```

## `./verify-chain.py`

Testnet's `OPEN` is expected: one test account has both roles there.
Run again after the Permission dApp's two updates and the creator's rekey of 2026-12-24.

```
mainnet: Voting dApp 3822542875, Permission dApp 3647489997
  PASS  the deployed program is the audited one  [79dcbebd925b3800]
  PASS  it reads the expected Permission dApp
  PASS  it was never updated  [1 txns]
  FIXED V1 one key is the Voting dApp's admin and the Permission dApp's creator  [6JJ6E4DW… rekeyed: no]
  PASS  the Permission dApp has the program with the limited writer  [9e4928c718b9bbb6, checks every text]
  FIXED V1 the key of the routine writer can change votes  [writer ZVR6FD4E…, creator V425B2DA… signs with FAG6RGCQ…]
        calls to the Permission dApp: 257 by its creator, 0 by the writer
        139 seats with votes; spare 4900000 µALGO
  FIXED V4 the balance doesn't pay for a new session with every seat voting  [left after it 739600 µALGO]
  PASS  no seat's votes are large enough to wedge a session (V5)  [largest 7298923, sum 119526323]
        creator = admin: True, session_count 1, shortest voting 150000, review 30000
testnet: Voting dApp 781319850, Permission dApp 750094865
  PASS  the deployed program is the audited one  [79dcbebd925b3800]
  PASS  it reads the expected Permission dApp
  PASS  it was never updated  [10 txns]
  OPEN  V1 one key is the Voting dApp's admin and the Permission dApp's creator  [D7CEQXTD… rekeyed: no]
  PASS  the Permission dApp has the program with the limited writer  [9e4928c718b9bbb6, checks every text]
  FIXED V1 the key of the routine writer can change votes  [writer ILGHGDF2…, creator D7CEQXTD… signs with D7CEQXTD…]
        calls to the Permission dApp: 646 by its creator, 0 by the writer
        139 seats with votes; spare 4724400 µALGO
  FIXED V4 the balance doesn't pay for a new session with every seat voting  [left after it 564000 µALGO]
  PASS  no seat's votes are large enough to wedge a session (V5)  [largest 7298923, sum 119526323]
        creator = admin: True, session_count 2, shortest voting 5, review 2
mainnet: Voting dApp 3807180709, of session 1 (earlier app)
  PASS  it still has the program first audited  [01be2c5a26ecf067]
  PASS  it was never updated  [17 txns]
PASS 12, FAIL 0, OPEN 1, FIXED 5
```

## `./run-attacks.sh -s`

The three named `weakness` are V4 (only `sessions create` guards it), the missing
deadline of V6, and V8.

```
attacks.py::TestRefused::test_refused_fee_is_never_taken_from_the_application PASSED
attacks.py::TestRefused::test_refused_one_seat_is_one_voter_however_often_it_votes PASSED
attacks.py::TestRefused::test_refused_duplicate_seat_in_one_set_final_is_not_double_counted PASSED
attacks.py::TestRefused::test_refused_amount_above_the_votes_cap PASSED
attacks.py::TestRefused::test_refused_sessions_do_not_touch_each_other PASSED
attacks.py::TestRefused::test_refused_seal_while_one_voter_is_unweighed PASSED
attacks.py::TestRefused::test_refused_a_method_call_with_any_other_on_completion PASSED
attacks.py::TestRefused::test_refused_every_call_fits_the_opcode_budget finalize with 8 options: 391
PASSED
attacks.py::TestRefused::test_refused_V2_the_tally_reports_a_program_update PASSED
attacks.py::TestRefused::test_refused_V3_amounts_change_in_the_group_that_seals_them PASSED
attacks.py::TestRefused::test_refused_V3_a_late_write_waits_the_whole_review PASSED
attacks.py::TestRefused::test_refused_V5_oversize_votes_do_not_wedge_the_session[18446744073709] PASSED
attacks.py::TestRefused::test_refused_V5_oversize_votes_do_not_wedge_the_session[18446744073710] PASSED
attacks.py::TestRefused::test_refused_V5_oversize_votes_do_not_wedge_the_session[18446744073709551615] PASSED
attacks.py::TestRefused::test_refused_V6_a_momentary_vote_or_review PASSED
attacks.py::TestRefused::test_refused_V7_deleting_the_app PASSED
attacks.py::TestWeakness::test_weakness_V4_an_empty_account_turns_voters_away PASSED
attacks.py::TestWeakness::test_weakness_V6_nothing_forces_the_admin_to_finish PASSED
attacks.py::TestWeakness::test_weakness_V8_a_seat_losing_its_votes_cannot_change_its_ballot PASSED
======================== 19 passed in 74.50s (0:01:14) =========================
```

## `./run-properties.sh`

```
properties.py::test_finalize_equals_the_rule PASSED [ 33%]
properties.py::test_totals_always_equal_the_ballots PASSED [ 66%]
properties.py::test_why_the_end_round_boundary_matters PASSED [100%]
============================== 3 passed in 9.82s ===============================
```

## `./mutate.py`

```
  SURVIVED swap: if total > winner_total -> if total >= winner_total
killed 55, survived 1
```
