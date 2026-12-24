# V10: Four small things in the scripts and docs

**Info** · fixed · checks: `verify.py`

> **Status 2026-12-24: fixed.** All four.

- **Reading needs the admin's key.** `show` and `period` only read, but load the
  admin's mnemonic. Fix: ask for it only in the commands that sign.
- **A public node compiles the program at deploy.** `deploy.py` sends TEAL to the
  node and deploys what comes back. The ARC-56 file already holds the bytes, so use
  those, or compare. (Both current apps were compared here and are right.)
- **CI compares only the approval TEAL.** The website and the error messages use the
  ARC-56 file, which can go stale unnoticed. It's right today.
- **The docs say nothing is deployed** (`README.md`, `docs/about.rst`).
