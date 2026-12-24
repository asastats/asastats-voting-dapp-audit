# V9: An indexer error reads as "voting hasn't ended"

**Low** · fixed · `dapp/network.py:432` `holdings_rounds` · check: `verify.py`

> **Status 2026-12-24: fixed.** The scripts ask the indexer for its latest round and let errors through.

`holdings_rounds` treats **every** indexer error as "this round isn't confirmed yet". A
rate limit (429) or a wrong address therefore tells the admin "Voting hasn't ended
yet!", and gives the tally a false `PROBLEM` about the file's rounds.

It fails safe: nothing wrong is written. But it misleads whoever is trying to fix it,
and public nodes do rate-limit: the website's node reads got 429s on testnet.

**Fix:** don't decide by the error. Ask the indexer for its latest round (`health()`),
return None for a later block, and let every error through. Checking for a 404 won't
work, because the SDK's `IndexerHTTPError` carries the message but no status code.
