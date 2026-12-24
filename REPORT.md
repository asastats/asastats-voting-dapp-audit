# ASA Stats Voting dApp: security audit

**Target** `dapp/contract.py` and the scripts beside it, voting-dapp `3b1b951`
**Deployed** mainnet `3822542875` (test app) · testnet `781319850`
**Dates** 2026-12-10, first audit, of voting-dapp `3897b78` (called `aa0a4de` in this
repository's first commits) in app `3807180709` · 2026-12-24, fixes and new app
checked, then the Permission dApp's new writer and its next program (app `3647489997`,
permission-dapp `bbc5204` and `1425dba`)
**Method** AI review, with attacks run on the compiled program. See [DISCLAIMER.md](DISCLAIMER.md)

## 1. Verdict

**The contract does what it says, and no outsider can bend it.** Someone without the
admin's key or the Permission dApp creator's key has no way found here to vote
twice, vote for another seat, raise a weight, spend the application's ALGO or stop a
session.

**The three weak safeguards on the admin are fixed in the new app:**

1. The admin has a key of its own; it no longer signs the Permission dApp's boxes. The
   service that writes them has a third key, which can't change votes
   ([V1](findings/V1-one-key.md)).
2. The tally checks the program, its updates, late writes and what the wallets held,
   and names the amounts it could not check ([V2](findings/V2-tally-agrees.md)).
3. An amount written late starts the shortest review again before the seal
   ([V3](findings/V3-review-not-binding.md)).

**The admin is still trusted.** It writes the amounts, and an update of the program
can change anything. Both show on chain and the tally reports an update, but only
afterwards. Some of this trust was accepted on purpose: giving up the sealed snapshot
on 2026-11-26 also gave up the bound "the admin can only lower a weight".

### Before a binding vote

| | do | state |
|---|---|---|
| 1 | An admin account whose key was never on a server, best a multisig | separate account; one key, not a multisig |
| 2 | A tally that checks the program, its updates and the last write | done |
| 3 | A seal that waits some rounds after the last `set_final` | done, 30,000 rounds |
| 4 | No overflow in `set_final` | done |
| 5 | No `delete`; minimum voting and review lengths | done; 150,000 and 30,000 rounds |
| 6 | Updates and a deadline for the admin | decided: updates stay, no deadline. The DAO should know both |
| 7 | A review by a person who knows Algorand, and one of the engine that measures holdings | **open** |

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

The new app's session numbers start after the earlier app's, and its shortest voting
and review are fixed at creation: no method changes them.

## 3. Who can do what

| method | who | guards |
|---|---|---|
| `create_application` | anyone, at creation | becomes the admin |
| `create_session` | admin | future start; ordered rounds; shortest voting and review; 2–8 options; threshold ½ to 1 |
| `vote` | seat with votes | session open, inside its rounds, known option |
| `set_final` | admin | after the end, before the seal, voters only |
| `seal_final` | admin | from the seal round and the shortest review after the last write, every voter weighed |
| `finalize` | anyone | sealed, once |
| update | admin | none other |
| delete | nobody | the method is gone |

Derived from the syntax tree by [verify.py](verification/verify.py).

**What each key could do if stolen**

| key | result of a vote | stop a vote | money |
|---|---|---|---|
| a governor's | that seat's vote | no | no |
| Permission dApp creator's | give or take seats' votes, with documents that explain them, or by an update; a weight still can't pass the ASASTATS the admin writes | a seat without votes can't vote; a session can't be blocked any more ([V5](findings/V5-votes-overflow.md)) | no |
| Permission dApp writer's, the one on a server | none: it can't change votes. It can change the website's permission and subscription values | no | the Permission dApp's spare ALGO can be locked in new boxes without votes, not taken |
| Voting dApp admin's | anything | yes | the application account's ALGO, through an update |

## 4. Findings

| id | severity | title | status |
|---|---|---|---|
| [V1](findings/V1-one-key.md) | **High** | One key is the admin and the Permission dApp's routine writer | fixed on mainnet |
| [V2](findings/V2-tally-agrees.md) | **Medium** | The tally agrees about things it did not check | fixed |
| [V3](findings/V3-review-not-binding.md) | **Medium** | The review period does not bind what is sealed | fixed |
| [V4](findings/V4-ballot-funding.md) | Low | When the application runs out of ALGO, late voters are turned away | fixed: `create` refuses |
| [V5](findings/V5-votes-overflow.md) | Low | One oversized `votes` value stops a session for good | fixed |
| [V6](findings/V6-no-time-limits.md) | Low | Nothing sets a shortest vote or review, or makes the admin finish | fixed, except the deadline |
| [V7](findings/V7-delete.md) | Low | Deleting the app ends every session and strands its ALGO | fixed |
| [V8](findings/V8-votes-change-mid-session.md) | Info | Votes changed during a session apply unevenly | accepted |
| [V9](findings/V9-indexer-errors.md) | Low | An indexer error reads as "voting hasn't ended" | fixed |
| [V10](findings/V10-small-things.md) | Info | Four small things in the scripts and docs | fixed |
| [V11](findings/V11-untested-boundary.md) | Info | The boundary that keeps totals correct has no unit test | fixed |

High means it defeats a safeguard the DAO would rely on. Medium means a safeguard is
weaker than stated. Low needs a privileged key, or is an availability problem
someone can repair. Severities assume a **binding** vote.

## 5. What held

Each was attacked or proven, not read:

- **The deployed program is the audited one** on both networks, and neither app was
  ever updated. The app of session 1 wasn't either. [verify-chain.py](verification/verify-chain.py)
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
- **The project's unit tests are good.** 55 of 56 deliberate breaks are caught. The one
  that isn't, the order of tied options, can't change a result: a tie never passes.
- **A fixed attack is refused.** Each attack that worked on the first app was run
  again on the new program.

The project's own suite passes: 225 unit tests, and 6 of 7 localnet tests (the
seventh needs an indexer the private node doesn't have). [Tealer](tools/tealer.md)
reports nothing that isn't a false positive or the intended admin update.

## 6. Not verified

- **The amounts.** Whether the engine measures ASASTATS correctly decides every
  vote, and it's a different codebase. This is the biggest gap.
- **Which machine holds which key.** The chain shows that the admin's, the creator's and
  the writer's keys differ. That only the writer's is on a server is the project's word;
  none was inspected.
- **The website**: the vote panel, the WalletConnect signing, the totals it shows.
- **The Permission dApp** beyond `votes_of` and its writer, and whether its votes are right,
  isn't part of this report. It has [an audit of its own](https://github.com/asastats/asastats-permission-dapp-audit),
  by the same AI system. Here [verify-chain.py](verification/verify-chain.py) only checks that the
  deployed program is one of the two tested there.
- **A Permission dApp swapped for a hostile program.** The AVM forbids re-entering
  the Voting dApp, but this was reasoned, not tested.
- **The testnet test and the localnet tally test** of the project weren't run.
- **Voting rules as governance**: quorum 0, thresholds, public votes, the 139 seats.
- **Review by a person who knows Algorand.** There has been none.
