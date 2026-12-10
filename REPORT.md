# ASA Stats Voting dApp: security audit

**Target** `dapp/contract.py` and the scripts beside it, voting-dapp `aa0a4de`
**Deployed** mainnet `3807180709` (test app) · testnet `777468304`
**Date** 2026-12-10
**Method** AI review, with attacks run on the compiled program. See [DISCLAIMER.md](DISCLAIMER.md)

## 1. Verdict

**The contract does what it says, and no outsider can bend it.** Someone without the
admin's key or the Permission dApp creator's key has no way found here to vote
twice, vote for another seat, raise a weight, spend the application's ALGO or stop a
session.

**It isn't ready to carry a binding vote**, because every number that decides one is
written by the admin, and three safeguards on the admin don't hold as intended:

1. The admin's key is meant to stay off the server, but the account is the same one
   that writes the Permission dApp's boxes ([V1](findings/V1-one-key.md)).
2. The tally governors can run says "Everything agrees" without checking the amounts
   or whether the program was swapped ([V2](findings/V2-tally-agrees.md)).
3. The review period doesn't limit what is sealed after it
   ([V3](findings/V3-review-not-binding.md)).

Some of this trust was accepted on purpose: giving up the sealed snapshot on
2026-11-26 also gave up the bound "the admin can only lower a weight". The findings
aren't about that choice. They are about the checks said to replace it.

**The running mainnet test session is fine to continue.** It isn't binding, and the
application account can pay for 164 ballots against 139 seats.

### Before the real DAO app

| | do | fixes | change to the contract? |
|---|---|---|---|
| 1 | Create it from a **new** account whose key was never on a server, best a multisig | V1 | no |
| 2 | Make the tally check the program, its updates and the last write; say what it can't check | V2, V3 | no |
| 3 | Refuse a seal until some rounds after the last `set_final` | V3 | yes, small |
| 4 | Remove the overflow in `set_final` | V5 | yes, one line |
| 5 | Decide on `delete`, on updates and on minimum voting and review lengths | V6, V7 | yes, small |

Row 1 matters most and costs nothing, but only at creation: the contract has no way
to change its admin.

## 2. What it is

A session is a box, and each voter's ballot is a box.

```
create_session ──▶ vote … vote ──▶ set_final … ──▶ seal_final ──▶ finalize
   admin          any seat           admin            admin         anyone
              start…end round    after end round   from seal round
```

A ballot's weight is `min(votes × 10⁶, lowest ASASTATS held while voting)`. The
contract reads `votes` from the Permission dApp when the seat votes. It can't see
the second number: the engine measures it and the admin writes it.

## 3. Who can do what

| method | who | guards |
|---|---|---|
| `create_application` | anyone, at creation | becomes the admin |
| `create_session` | admin | future start; ordered rounds; 2–8 options; threshold ½ to 1 |
| `vote` | seat with votes | session open, inside its rounds, known option |
| `set_final` | admin | after the end, before the seal, voters only |
| `seal_final` | admin | from the seal round, every voter weighed |
| `finalize` | anyone | sealed, once |
| update, delete | admin | none other |

Derived from the syntax tree by [verify.py](verification/verify.py).

**What each key could do if stolen**

| key | result of a vote | stop a vote | money |
|---|---|---|---|
| a governor's | that seat's vote | no | no |
| Permission dApp creator's | give or take seats' votes; a weight still can't pass the ASASTATS the admin writes | yes, see [V5](findings/V5-votes-overflow.md) | no |
| Voting dApp admin's | anything | yes | the application account's ALGO, through an update |

## 4. Findings

| id | severity | title |
|---|---|---|
| [V1](findings/V1-one-key.md) | **High** | One key is the admin and the Permission dApp's routine writer |
| [V2](findings/V2-tally-agrees.md) | **Medium** | The tally agrees about things it did not check |
| [V3](findings/V3-review-not-binding.md) | **Medium** | The review period does not bind what is sealed |
| [V4](findings/V4-ballot-funding.md) | Low | When the application runs out of ALGO, late voters are turned away |
| [V5](findings/V5-votes-overflow.md) | Low | One oversized `votes` value stops a session for good |
| [V6](findings/V6-no-time-limits.md) | Low | Nothing sets a shortest vote or review, or makes the admin finish |
| [V7](findings/V7-delete.md) | Low | Deleting the app destroys the record and strands its ALGO |
| [V8](findings/V8-votes-change-mid-session.md) | Info | Votes changed during a session apply unevenly |
| [V9](findings/V9-indexer-errors.md) | Low | An indexer error reads as "voting hasn't ended" |
| [V10](findings/V10-small-things.md) | Info | Four small things in the scripts and docs |
| [V11](findings/V11-untested-boundary.md) | Info | The boundary that keeps totals correct has no unit test |

High means it defeats a safeguard the DAO would rely on. Medium means a safeguard is
weaker than stated. Low needs a privileged key, or is an availability problem
someone can repair. Severities assume a **binding** vote.

## 5. What held

Each was attacked or proven, not read:

- **The deployed program is the audited one** on both networks, and neither app was
  ever updated. [verify-chain.py](verification/verify-chain.py)
- **Totals are exact** after any generated order of votes, changed votes, writes,
  corrections and repeated seats.
  [properties.py](verification/properties.py)
- **`finalize` follows the rule** for 400 generated sessions, agrees with the tally,
  and Abstain never wins. A threshold of at least a half makes the winner unique.
- **One seat is one voter**, however often it votes.
- **A weight can't pass the seat's votes**, whatever amount the admin writes.
- **Voting can't drain the application.** The inner call's fee is 0, and a caller
  who underpays is refused.
- **Sessions don't touch each other.**
- **Every call fits its opcode budget.** `finalize` with eight options uses 391 of 700.
- **The project's unit tests are good.** 44 of 48 deliberate breaks were caught; of
  the four that weren't, only [V11](findings/V11-untested-boundary.md) could matter.

The project's own suite passes: 163 unit tests, and 6 of 7 localnet tests (the
seventh needs an indexer the private node doesn't have). [Tealer](tools/tealer.md)
reports nothing that isn't a false positive or the intended admin update and delete.

## 6. Not verified

- **The amounts.** Whether the engine measures ASASTATS correctly decides every
  vote, and it's a different codebase. This is the biggest gap.
- **Which machine holds the admin's key.** V1 rests on the project's own notes plus
  what the chain shows; no server was inspected.
- **The website**: the vote panel, the WalletConnect signing, the totals it shows.
- **The Permission dApp** beyond `votes_of`, and whether its votes are right.
- **A Permission dApp swapped for a hostile program.** The AVM forbids re-entering
  the Voting dApp, but this was reasoned, not tested.
- **The testnet test and the localnet tally test** of the project weren't run.
- **Voting rules as governance**: quorum 0, thresholds, public votes, the 139 seats.
- **Review by a person who knows Algorand.** There has been none.
