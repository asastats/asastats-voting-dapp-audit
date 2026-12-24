# Disclaimer

**This audit was produced by an AI system**: a large language model read the code,
wrote the attacks, ran them and wrote these documents. **No human with Algorand
smart-contract experience has reviewed it.** The check of the fixes on 2026-12-24 was
made the same way.

The contract was also written with the help of an AI system. A second model of the
same kind can share the first one's blind spots, so this is weaker evidence than an
independent reading would be.

The history of the ASA Stats router audit shows how AI
audits go wrong: fluent statements nobody checked. The answer here is the same as
there. A claim in the report is either a command in [verification/](verification/)
or is listed as unverified in [REPORT.md §6](REPORT.md#6-not-verified). It happened
during this audit too: a check in `verify.py` first reported an open finding as
fixed, because its pattern matched an unrelated line.

This is not a guarantee, not a substitute for a professional audit, and not a review
of the engine that measures holdings, of the website's vote panel or of any wallet.
