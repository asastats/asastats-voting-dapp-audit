# V5: One oversized `votes` value stops a session for good

**Low** · fixed · `dapp/contract.py` `set_final` · attack:
`test_weakness_V5_oversize_votes_wedge_the_session`

> **Status 2026-12-24: fixed.** The contract divides before it compares. Attack now:
> `test_refused_V5_oversize_votes_do_not_wedge_the_session`. Since the Permission dApp's
> update the same day, the job that writes the boxes can't change votes either.
>
> **Later the same day** the Permission dApp's next program ([`1425dba`](https://github.com/asastats/permission-dapp/commit/1425dba)) made
> votes this large impossible: they have to be the whole part of the documents' sum, in 64 bits.

## What
`set_final` computes `max_votes × 1,000,000` in 64 bits. From 18,446,744,073,710
votes up, that overflows and the call fails, for every amount. That seat can never be
weighed, `seal_final` needs every voter weighed, and the session **can't be closed**
short of updating the program.

The largest real value today is 7,298,923, so this doesn't happen by accident. It
takes the Permission dApp creator's key, or a bug in the job that writes the boxes.

## Why it matters
Once V1 is fixed, the Permission dApp's key is the less protected of the two. It
isn't supposed to be able to stop a vote.

## Fix
Compare without multiplying first. The result is the same and can't overflow:

```python
votes = ballot.max_votes.as_uint64()
weight = amounts[index].as_uint64()
if weight // MICRO >= votes:
    weight = votes * MICRO  # at most `weight`, so it fits
```

This fix wasn't compiled or run for the audit.
