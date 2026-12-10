# ASA Stats Voting dApp: security audit

An audit of the [ASA Stats](https://asastats.com) DAO's on-chain voting contract
and the scripts that run its sessions.

**[Read the report →](REPORT.md)** · **[Findings →](findings/)** ·
**[What this is worth →](DISCLAIMER.md)**

## The short version

**No way was found for an outsider to change a vote, a weight or a result.** The
contract is small, holds no user funds, and its access control is complete. The
program on mainnet and testnet is byte for byte what the source compiles to.

**What was found is about the admin.** The contract trusts one account with every
number that decides a vote, and the things meant to keep that account honest are
weaker than they look:

| | | |
|---|---|---|
| [V1](findings/V1-one-key.md) | **High** | One unrekeyed account is both the Voting dApp's admin and the Permission dApp's routine box writer |
| [V2](findings/V2-tally-agrees.md) | **Medium** | The independent tally says "Everything agrees" about things it did not check |
| [V3](findings/V3-review-not-binding.md) | **Medium** | The amounts can change after the review, in the transaction group that seals them |

Eight more are Low or informational. **Eleven findings**;
their status is in [findings/](findings/).

Mainnet `3807180709` is a test app whose sessions are not binding, so V1–V3 decide
nothing today. They should be settled **before the real DAO app is deployed**. That
app is a new one, which makes this the cheap moment: the contract fixes need no
migration.

## Check it yourself

```bash
cd verification
export VOTING_DAPP=/path/to/voting-dapp
python3 verify.py          # the source: access control, compile, copies that must agree
python3 verify-chain.py    # what is deployed, from public nodes
./node.sh start && ./run-attacks.sh; ./node.sh stop   # 19 attacks on the compiled program
./run-properties.sh        # generated inputs against the counting rule
python3 mutate.py          # break each rule; do the project's tests notice?
```

The report and [RESULTS.md](verification/RESULTS.md) describe revision `aa0a4de`. The
scripts have since moved to the code that follows it, where a fixed attack is named
`refused`; for the audited revision, use commit `0fe5f4f` of this repository.

Nothing here signs or sends on a public network. The attacks run on a throwaway
private node in Docker. Recorded output: [RESULTS.md](verification/RESULTS.md).

A finding's check reads `OPEN` while the weakness exists and `FIXED` once it's gone.
An attack named `weakness` *passes* while the weakness is real.

## The contract

| | |
|---|---|
| source | `dapp/contract.py`, 360 lines of Algorand Python, PuyaPy 5.9.0 |
| audited revision | `aa0a4de` (workspace commit; `contract.py` unchanged since `76d33d6`) |
| compiled | 1,291 bytes, sha256 `01be2c5a…6031` |
| mainnet | [`3807180709`](https://allo.info/application/3807180709), a **test** app |
| testnet | `777468304` |
| reads | Permission dApp `3647489997` (mainnet), `750094865` (testnet) |
