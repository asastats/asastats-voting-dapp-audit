# Findings

Eleven, found on 2026-12-10 in the app of session 1, `3807180709`. Severities assume a
binding vote. Each file describes the weakness as it was found; its first lines say what
became of it. Status on 2026-12-24: **code** means fixed in the project's scripts;
**new app** means fixed in the contract or the creation of `3822542875`.

| id | severity | title | contract change? | status |
|---|---|---|---|---|
| [V1](V1-one-key.md) | **High** | One key is the admin and the Permission dApp's routine writer | no | new app, on mainnet; Permission dApp updated |
| [V2](V2-tally-agrees.md) | **Medium** | The tally agrees about things it did not check | no | code |
| [V3](V3-review-not-binding.md) | **Medium** | The review period does not bind what is sealed | yes | new app |
| [V4](V4-ballot-funding.md) | Low | When the application runs out of ALGO, late voters are turned away | no | code (`create` refuses without the ALGO) |
| [V5](V5-votes-overflow.md) | Low | One oversized `votes` value stops a session for good | yes | new app |
| [V6](V6-no-time-limits.md) | Low | Nothing sets a shortest vote or review, or makes the admin finish | yes | new app, except the deadline: accepted |
| [V7](V7-delete.md) | Low | Deleting the app destroys the record and strands its ALGO | yes | new app |
| [V8](V8-votes-change-mid-session.md) | Info | Votes changed during a session apply unevenly | no | accepted |
| [V9](V9-indexer-errors.md) | Low | An indexer error reads as "voting hasn't ended" | no | code |
| [V10](V10-small-things.md) | Info | Four small things in the scripts and docs | no | code |
| [V11](V11-untested-boundary.md) | Info | The boundary that keeps totals correct has no unit test | no | code |
