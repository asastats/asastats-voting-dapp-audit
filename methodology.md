# Method

1. Read all of `contract.py`, its TEAL, and the five scripts that run sessions.
2. Compiled it fresh and compared bytes with both deployed apps.
3. Wrote each suspicion as an attack on the compiled program and ran it on a private
   node. A suspicion that could not be demonstrated was dropped.
4. Stated the counting rule as properties and let `hypothesis` pick the inputs.
5. Broke the contract 48 ways to see whether the project's tests notice.
6. After the fixes: ran all of it again on the new program, with the attacks and breaks
   that belong to it, and compared the new app on chain with the compiled source.

**Scope.** In: `frontend/website/votingdapp`, its deployed apps, and the one
Permission dApp method it calls. Out: see [REPORT.md §6](REPORT.md#6-not-verified).

**Reading the checks.** An attack named `weakness` passes while the weakness exists,
so a green run doesn't mean a safe contract. After a fix, invert the test.
