# Findings

Eleven, all open on 2026-12-10. Severities assume a binding vote.

| id | severity | title | contract change? |
|---|---|---|---|
| [V1](V1-one-key.md) | **High** | One key is the admin and the Permission dApp's routine writer | no |
| [V2](V2-tally-agrees.md) | **Medium** | The tally agrees about things it did not check | no |
| [V3](V3-review-not-binding.md) | **Medium** | The review period does not bind what is sealed | yes |
| [V4](V4-ballot-funding.md) | Low | When the application runs out of ALGO, late voters are turned away | no |
| [V5](V5-votes-overflow.md) | Low | One oversized `votes` value stops a session for good | yes |
| [V6](V6-no-time-limits.md) | Low | Nothing sets a shortest vote or review, or makes the admin finish | yes |
| [V7](V7-delete.md) | Low | Deleting the app destroys the record and strands its ALGO | yes |
| [V8](V8-votes-change-mid-session.md) | Info | Votes changed during a session apply unevenly | no |
| [V9](V9-indexer-errors.md) | Low | An indexer error reads as "voting hasn't ended" | no |
| [V10](V10-small-things.md) | Info | Four small things in the scripts and docs | no |
| [V11](V11-untested-boundary.md) | Info | The boundary that keeps totals correct has no unit test | no |
