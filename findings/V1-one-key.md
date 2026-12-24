# V1: One key is the admin and the Permission dApp's routine writer

**High** · fixed on mainnet · deployment, not code · check: `verify-chain.py`

> **Status 2026-12-24: fixed on mainnet.** The new app `3822542875` was created by a new account, `6JJ6E4DW…`, with its
> own key ([verify-chain.py](../verification/verify-chain.py)), and the deploy script refuses the Permission
> dApp creator's key on mainnet. It is one key, not a multisig. Testnet still shares one
> key; nothing depends on it.

## What
The project decided that the Voting dApp's admin key stays off the server. But on
mainnet one account, `V425B2DA…`, is both

- the admin of Voting dApp `3807180709`, and
- the creator of Permission dApp `3647489997`, the only account that may write
  seats' votes.

It isn't rekeyed, so both roles are signed by **the same private key**. Testnet has
the same arrangement with `D7CEQXTD…`.

Writing seats' votes is routine work: the account has made 251 such writes, and the
project's notes say a background service on a web server does them with this key. If
so, the admin key **is** on the server. (The notes are from 2026-11-15. No server was
inspected for this audit.)

## Why it matters
Whoever gets into that server gets the admin's powers: write any final amounts, seal
them, or replace the program. A weight is the lower of two numbers precisely so that
two parties have to be wrong. With one key behind both, it's one party.

## Fix
Create the real DAO app from a **new account** whose key has never been on a server,
best a multisig. The scripts already support it: set `CREATOR_MAINNET_*` in the
Voting dApp's own `.env`. No contract change is needed.

It has to be done at creation, because the contract has no `set_admin`. Rekeying
`V425B2DA…` doesn't separate the roles, since a rekey moves both.
