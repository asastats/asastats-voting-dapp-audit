#!/usr/bin/env python3
"""Break the contract one rule at a time and see whether the project's unit tests notice.

    VOTING_DAPP=/path/to/voting-dapp python3 mutate.py

Works on a copy in a temporary folder. A survivor is a rule no unit test protects.
"""

import ast
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("VOTING_DAPP", HERE / "../../frontend/website/votingdapp"))
SWAPS = [  # (exact text, replacement): each must occur once
    ("Global.round >= session.start_round", "Global.round > session.start_round"),
    ("Global.round <= session.end_round", "Global.round < session.end_round"),
    ("Global.round > session.end_round", "Global.round >= session.end_round"),
    ("Global.round >= session.seal_round", "Global.round > session.seal_round"),
    (
        "option < session.options_count.as_uint64()",
        "option <= session.options_count.as_uint64()",
    ),
    ("threshold_num * 2 >= threshold_den", "threshold_num * 2 > threshold_den"),
    ("threshold_den <= MAX_THRESHOLD_DEN", "threshold_den < MAX_THRESHOLD_DEN"),
    ("options_count <= MAX_OPTIONS", "options_count < MAX_OPTIONS"),
    ("abstain < options_count", "abstain <= options_count"),
    ("decisive >= 2", "decisive >= 1"),
    ("weight // MICRO >= max_votes", "weight // MICRO < max_votes"),
    ("weight // MICRO >= max_votes", "weight // MICRO > max_votes"),
    ("session.written_round = arc4.UInt64(Global.round)", "pass"),
    (
        "session.written_round.as_uint64() + self.min_review",
        "session.written_round.as_uint64()",
    ),
    ("end_round - start_round >= self.min", "end_round - start_round > self.min"),
    ("seal_round - end_round >= self.min", "seal_round - end_round > self.min"),
    ("self.session_count = sessions_before", "pass"),
    ("total -= ballot.weight.as_uint64()", "total -= UInt64(0)"),
    ("if total > winner_total", "if total >= winner_total"),
    ("turnout >= session.quorum.as_uint64()", "turnout > session.quorum.as_uint64()"),
    (
        "            > decisive * session.threshold_num",
        "            >= decisive * session.threshold_num",
    ),
    ("if index != abstain:", "if True:"),
    ("ballot.weighed = arc4.Bool(True)", "ballot.weighed = arc4.Bool(False)"),
    ("if key not in self.ballots:", "if True:"),
]


def mutants(source):
    rows = source.splitlines(keepends=True)
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Assert):
            indent = " " * node.col_offset
            changed = rows.copy()
            changed[node.lineno - 1 : node.end_lineno] = [f"{indent}pass\n"]
            yield f"drop: {ast.unparse(node.msg)}  (line {node.lineno})", "".join(
                changed
            )
    for old, new in SWAPS:
        if source.count(old) != 1:
            print(f"  STALE {old!r} occurs {source.count(old)} times")
            continue
        yield f"swap: {old.strip()} -> {new.strip()}", source.replace(old, new)


def passes(folder):
    env = {k: v for k, v in os.environ.items() if k != "DJANGO_SETTINGS_MODULE"}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(folder))
    return (
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-p",
                "no:django",
                "-p",
                "no:cacheprovider",
                "-c",
                "/dev/null",
                "-x",
                "-q",
                "dapp/tests/test_contract.py",
            ],
            cwd=folder,
            env=env,
            capture_output=True,
        ).returncode
        == 0
    )


with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary)
    shutil.copytree(
        ROOT / "dapp",
        folder / "dapp",
        ignore=shutil.ignore_patterns(".env", "__pycache__", "check"),
    )
    target = folder / "dapp/contract.py"
    original = target.read_text()
    if not passes(folder):
        sys.exit("the unit tests fail before any change")
    killed, survived = 0, []
    for name, text in mutants(original):
        target.write_text(text)
        if passes(folder):
            survived.append(name)
            print(f"  SURVIVED {name}")
        else:
            killed += 1
    print(f"killed {killed}, survived {len(survived)}")
