# Recorded output

Run 2026-12-10 against voting-dapp `aa0a4de`. Reproduce with the command above each block.

## `./verify.py`

```
Access control
  PASS  eight entry points  [create_application, update_application, delete_application, create_session, vote, set_final, seal_final, finalize]
  PASS  exactly five refuse anyone but the admin, before doing anything else  [create_session, delete_application, seal_final, set_final, update_application]
  PASS  the admin is written only at creation  [__init__ and create_application]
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
  PASS  a fresh compile equals the ARC-56 file's byteCode  [1291 bytes, sha256 01be2c5a26ecf067e69291688b588851b00a039c2ceba78f2d3a93904c976031]
  PASS  and the hash the report names
Copies that have to agree
  PASS  Session layout: contract and scripts
  PASS  Session is 196 bytes
  PASS  Ballot layout: contract and scripts
  PASS  Ballot is 26 bytes
  PASS  MICRO, NOT_VOTED: contract and scripts
  PASS  Voted selector: program and tally
Findings, off-chain
  OPEN  V2 the tally agrees without saying the amounts are unchecked
  OPEN  V2 the tally never looks at the program or its updates
  OPEN  V2 a sealed session tallied without its final file is no problem
  OPEN  V9 a 429 from the indexer reads as 'voting hasn't ended'  [(None, None)]
  OPEN  V10 the read-only `show` loads the admin's key
  OPEN  V10 the deploy has the node compile the program
  OPEN  V10 CI compares the approval TEAL only
  OPEN  V10 the README says nothing is deployed
PASS 19, FAIL 0, SKIP 0, OPEN 8, FIXED 0
```

## `./verify-chain.py`

```
mainnet: Voting dApp 3807180709, Permission dApp 3647489997
  PASS  the deployed program is the audited one  [01be2c5a26ecf067]
  PASS  it reads the expected Permission dApp
  PASS  it was never updated  [2 txns]
  OPEN  V1 one key is the Voting dApp's admin and the Permission dApp's creator  [V425B2DA… rekeyed: no]
        that account made 252 calls to the Permission dApp
        139 seats with votes; spare 4815500 µALGO pays for 164 ballots; after a full session and the next session's box, 22 ballots
  OPEN  V4 the balance doesn't cover this session and the next with every seat voting
  PASS  no seat's votes are large enough to wedge a session (V5)  [largest 7298923, sum 119526323]
        creator = admin: True, sessions 1
testnet: Voting dApp 777468304, Permission dApp 750094865
  PASS  the deployed program is the audited one  [01be2c5a26ecf067]
  PASS  it reads the expected Permission dApp
  PASS  it was never updated  [16 txns]
  OPEN  V1 one key is the Voting dApp's admin and the Permission dApp's creator  [D7CEQXTD… rekeyed: no]
        that account made 608 calls to the Permission dApp
        139 seats with votes; spare 7639700 µALGO pays for 260 ballots; after a full session and the next session's box, 118 ballots
  OPEN  V4 the balance doesn't cover this session and the next with every seat voting
  PASS  no seat's votes are large enough to wedge a session (V5)  [largest 7298923, sum 119526323]
        creator = admin: True, sessions 1
PASS 8, FAIL 0, OPEN 4, FIXED 0
```

## `./run-attacks.sh`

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
attacks.py::TestWeakness::test_weakness_V2_a_program_update_is_invisible_to_the_tally PASSED
attacks.py::TestWeakness::test_weakness_V3_amounts_change_in_the_group_that_seals_them PASSED
attacks.py::TestWeakness::test_weakness_V5_oversize_votes_wedge_the_session[18446744073709-False] PASSED
attacks.py::TestWeakness::test_weakness_V5_oversize_votes_wedge_the_session[18446744073710-True] PASSED
attacks.py::TestWeakness::test_weakness_V5_oversize_votes_wedge_the_session[18446744073709551615-True] PASSED
attacks.py::TestWeakness::test_weakness_V4_an_empty_account_turns_voters_away PASSED
attacks.py::TestWeakness::test_weakness_V6_voting_and_review_can_last_a_moment PASSED
attacks.py::TestWeakness::test_weakness_V6_nothing_forces_the_admin_to_finish PASSED
attacks.py::TestWeakness::test_weakness_V7_delete_loses_the_record_and_the_algo PASSED
attacks.py::TestWeakness::test_weakness_V8_a_seat_losing_its_votes_cannot_change_its_ballot PASSED
============================= 18 passed in 31.03s ==============================
```

## `./run-properties.sh`

```
properties.py::test_finalize_equals_the_rule PASSED [ 33%]
properties.py::test_totals_always_equal_the_ballots PASSED [ 66%]
properties.py::test_why_the_end_round_boundary_matters PASSED [100%]
============================== 3 passed in 2.90s ===============================
```

## `./mutate.py`

```
  SURVIVED swap: Global.round > session.end_round -> Global.round >= session.end_round
  SURVIVED swap: threshold_den <= MAX_THRESHOLD_DEN -> threshold_den < MAX_THRESHOLD_DEN
  SURVIVED swap: options_count <= MAX_OPTIONS -> options_count < MAX_OPTIONS
  SURVIVED swap: if total > winner_total -> if total >= winner_total
killed 44, survived 4
```


# After the fixes

Run 2026-12-10 against the code for the next app (1,394 bytes, sha256
`79dcbebd925b3800219e9775ea7612164dfe90ac4320fcfcec92dc09b38f0d3c`), not deployed yet.

- `verify.py`: PASS 20, FAIL 0, OPEN 0, FIXED 9
- `run-attacks.sh`: 19 passed, 16 of them `refused`; 3 weaknesses left (V4, V6's deadline, V8)
- `run-properties.sh`: 3 passed
- `mutate.py`: killed 53, survived 3; unit tests for two of the three limits added after.
  The third, which option leads in a tie, can't change a result: a tie never passes.
