# ASA Stats Voting dApp: security audit

An audit of the [ASA Stats](https://asastats.com) DAO's on-chain voting contract
and the scripts that run its sessions.

**[Read the report →](REPORT.md)** · **[Findings →](findings/)** ·
**[What this is worth →](DISCLAIMER.md)**

## The short version

**No way was found for an outsider to change a vote, a weight or a result.** The
contract is small, holds no user funds, and its access control is complete. The
program on mainnet and testnet is byte for byte what the source compiles to.

**The weak side was the admin**, one account that writes every number deciding a
vote. The audit of 2026-12-10 found three safeguards on it weaker than they looked.
All three are fixed in the app created on 2026-12-24:

| | | | |
|---|---|---|---|
| [V1](findings/V1-one-key.md) | **High** | One account was both the Voting dApp's admin and the Permission dApp's routine box writer | separate keys, and the routine writer can't change votes |
| [V2](findings/V2-tally-agrees.md) | **Medium** | The independent tally said "Everything agrees" about things it did not check | the tally checks or names them |
| [V3](findings/V3-review-not-binding.md) | **Medium** | The amounts could change after the review, in the transaction group that seals them | a late write starts the review again |

Eight more are Low or informational. Of **eleven findings**, nine are fixed, one is
fixed in part (V6: no deadline for the admin) and one is accepted (V8). Status:
[findings/](findings/).

**What stays true:** the admin still writes the amounts and can still update the
program. Governors can see both on chain and recount with the tally; the contract
doesn't prevent them. Nobody with Algorand experience has reviewed this
([what it is worth](DISCLAIMER.md)).

Mainnet `3822542875` is a **test** app: its sessions are not binding.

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

Use voting-dapp [`3b1b951`](https://github.com/asastats/voting-dapp/commit/3b1b951) or later. To
see the weaknesses themselves, use commit `0fe5f4f` of this repository with voting-dapp
[`3897b78`](https://github.com/asastats/voting-dapp/commit/3897b78), the code first audited.

Nothing here signs or sends on a public network. The attacks run on a throwaway
private node in Docker. Recorded output: [RESULTS.md](verification/RESULTS.md).

A finding's check reads `OPEN` while the weakness exists and `FIXED` once it's gone.
An attack named `weakness` *passes* while the weakness is real.

## The contract

| | current | first audited |
|---|---|---|
| source, `dapp/contract.py` | [`3b1b951`](https://github.com/asastats/voting-dapp/commit/3b1b951) | [`3897b78`](https://github.com/asastats/voting-dapp/commit/3897b78) |
| compiled, PuyaPy 5.9.0 | 1,394 bytes, sha256 `79dcbebd…0d3c` | 1,291 bytes, sha256 `01be2c5a…6031` |
| mainnet, **test** apps | [`3822542875`](https://allo.info/application/3822542875), from session 2 | [`3807180709`](https://allo.info/application/3807180709), session 1 |
| testnet | `781319850` | `777468304` |
| reads | Permission dApp `3647489997` (mainnet), `750094865` (testnet) | the same |
