# Tealer 0.1.2

Run 2026-12-24 on the approval TEAL, after removing `#pragma typetrack false`, which
this version can't parse: `tealer detect --contracts <file>`.

| detector | paths | reading |
|---|---|---|
| `unprotected-updatable`, `unprotected-deletable` | 5 each | **false positive** |
| `is-updatable`, `is-deletable` | 10 and 9 | false positives, plus the intended admin update; the program has no delete ([V7](../findings/V7-delete.md)) |
| `rekey-to`, `missing-fee-check` | 22 each | not applicable: they are logic-signature checks, and this is an application |
| `can-close-account`, `can-close-asset`, `group-size-check` | 0 | nothing to find: the program sends no payment or asset and reads no group |

The false positives run through `vote` and `finalize`. Those sit behind
`txn OnCompletion; !; assert`, which only lets NoOp through; Tealer doesn't model the
`!`. The attack `test_refused_a_method_call_with_any_other_on_completion` confirms
it: even the admin can't update or delete through a method call.

On the program first audited (2026-12-10): 5, 11 and 24 paths, the same reading.
