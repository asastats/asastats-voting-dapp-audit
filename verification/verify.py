#!/usr/bin/env python3
"""Claims about the Voting dApp's source, as commands. No node, key or network needed.

    VOTING_DAPP=/path/to/voting-dapp python3 verify.py

`holds` lines are properties the report relies on. `open` lines are findings: they read
OPEN while the weakness is there and FIXED once it is gone. Exit 1 only if a `holds` fails.
"""

import ast
import base64
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = Path(
    os.environ.get("VOTING_DAPP", HERE / "../../frontend/website/votingdapp")
).resolve()
sys.path.insert(0, str(ROOT))
COUNTS = {"PASS": 0, "FAIL": 0, "SKIP": 0, "OPEN": 0, "FIXED": 0}


def line(result, label, detail=""):
    COUNTS[result] += 1
    print(f"  {result:5} {label}{f'  [{detail}]' if detail else ''}")


def holds(label, condition, detail=""):
    line("PASS" if condition else "FAIL", label, detail)


def still_open(label, condition, detail=""):
    line("OPEN" if condition else "FIXED", label, detail)


source = (ROOT / "dapp/contract.py").read_text()
teal = (ROOT / "dapp/artifacts/VotingDApp.approval.teal").read_text()
code = "\n".join(row for row in teal.splitlines() if not row.strip().startswith("//"))
spec = json.loads((ROOT / "dapp/artifacts/VotingDApp.arc56.json").read_text())
tree = ast.parse(source)
contract = next(
    node
    for node in tree.body
    if isinstance(node, ast.ClassDef) and node.name == "VotingDApp"
)
methods = {}
for node in contract.body:
    if isinstance(node, ast.FunctionDef) and any(
        "abimethod" in ast.unparse(item) or "baremethod" in ast.unparse(item)
        for item in node.decorator_list
    ):
        methods[node.name] = node


def admin_gated(node):
    """True when the admin assert is the method's first statement after the docstring."""
    first = next(item for item in node.body if not isinstance(item, ast.Expr))
    return isinstance(first, ast.Assert) and "Txn.sender == self.admin" in ast.unparse(
        first
    )


print("Access control")
gated = {name for name, node in methods.items() if admin_gated(node)}
holds("seven entry points", len(methods) == 7, ", ".join(methods))
holds(
    "exactly four refuse anyone but the admin, before doing anything else",
    gated
    == {
        "update_application",
        "create_session",
        "set_final",
        "seal_final",
    },
    ", ".join(sorted(gated)),
)
holds(
    "the admin is written only at creation",
    source.count("self.admin =") == 2 and code.count('"admin"') >= 1,
    "__init__ and create_application",
)
holds("V7 the app cannot be deleted", "delete_application" not in source)
holds("there is no way to change the admin", "set_admin" not in source)
holds(
    "a method with arguments runs only as NoOp",
    "txn OnCompletion\n    !\n    assert" in code,
)

print("What the program can do")
holds("one inner transaction, the votes_of call", code.count("itxn_submit") == 1)
fields = set(re.findall(r"itxn_field (\w+)", code))
holds(
    "that call sets no receiver, amount, rekey or close",
    fields == {"ApplicationID", "ApplicationArgs", "TypeEnum", "Fee"},
    ", ".join(sorted(fields)),
)
holds("its fee is 0", re.search(r"intc_1 // 0\n\s+itxn_field Fee", code) is not None)
holds(
    "it reads no balance and no asset",
    not re.search(r"\b(balance|asset_holding_get|acct_params_get|min_balance)\b", code),
)
holds("no box is ever deleted", "box_del" not in code)
holds("no local state", "app_local" not in code)

print("The compiled program")
if shutil.which("puyapy"):
    with tempfile.TemporaryDirectory() as folder:
        shutil.copy(ROOT / "dapp/contract.py", folder)
        subprocess.run(
            ["puyapy", "contract.py", "--out-dir", "out", "--output-bytecode"],
            cwd=folder,
            capture_output=True,
            check=True,
        )
        fresh = (Path(folder) / "out/VotingDApp.approval.bin").read_bytes()
    digest = hashlib.sha256(fresh).hexdigest()
    holds(
        "a fresh compile equals the ARC-56 file's byteCode",
        fresh == base64.b64decode(spec["byteCode"]["approval"]),
        f"{len(fresh)} bytes, sha256 {digest}",
    )
    holds(
        "and the hash the report names",
        digest == "79dcbebd925b3800219e9775ea7612164dfe90ac4320fcfcec92dc09b38f0d3c",
    )
else:
    line("SKIP", "a fresh compile equals the ARC-56 file", "puyapy not installed")
    line("SKIP", "and the hash the report names", "puyapy not installed")

print("Copies that have to agree")
if importlib.util.find_spec("algosdk"):
    from algosdk import error
    from dapp import configuration, helpers, network, tally

    sizes = {
        "arc4.UInt64": 8,
        "arc4.UInt8": 1,
        "arc4.Bool": 1,
        "Hash": 32,
        "Totals": 64,
    }
    for struct, layout, total in (
        ("Session", configuration.SESSION_LAYOUT, 204),
        ("Ballot", configuration.BALLOT_LAYOUT, 26),
    ):
        fields = tuple(
            (item.target.id, sizes[ast.unparse(item.annotation)])
            for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == struct
            for item in node.body
            if isinstance(item, ast.AnnAssign)
        )
        holds(f"{struct} layout: contract and scripts", fields == layout)
        holds(f"{struct} is {total} bytes", sum(size for _, size in fields) == total)
    holds(
        "MICRO, NOT_VOTED: contract and scripts",
        f"MICRO = {configuration.MICRO:_}" in source
        and f"NOT_VOTED = {configuration.NOT_VOTED}" in source,
    )
    holds("Voted selector: program and tally", tally.VOTED_SELECTOR.hex() in code)

    print("Findings, off-chain")
    base = {
        "start_round": 10,
        "end_round": 20,
        "seal_round": 30,
        "options_count": 2,
        "abstain": 255,
        "quorum": 0,
        "threshold_num": 1,
        "threshold_den": 2,
        "proposal_hash": "00" * 32,
        "final_hash": "ab" * 32,
        "status": 2,
        "winner": 0,
        "voters_count": 1,
        "weighed_count": 1,
        "totals": [5_000_000, 0],
        "written_round": 25,
    }
    ballot = {
        "option": 0,
        "max_votes": 5,
        "eligible": 5_000_000,
        "weight": 5_000_000,
        "weighed": True,
    }
    event = {
        "session_id": 1,
        "seat": "SEAT",
        "option": 0,
        "max_votes": 5,
        "round": 12,
        "txid": "T",
    }
    created = {
        "round": 5,
        "txid": "C",
        "on_completion": "noop",
        "args": [],
        "logs": [tally.RETURN_PREFIX + (1).to_bytes(8, "big")],
    }
    history = [created]
    # the seat is said to hold 5 ASASTATS; nothing compares that with the chain
    report = tally.tally_session(
        1,
        base,
        {"SEAT": ballot},
        {
            "amounts": {"SEAT": 5_000_000},
            "hash": "ab" * 32,
            "rounds": (1, 2),
            "file_rounds": (1, 2),
            "wallet_problems": [],
            "elsewhere": ["SEAT"],
        },
        [event],
        {"SEAT": 5},
        40,
        history,
        True,
    )
    still_open(
        "V2 the tally agrees without saying the amounts are unchecked",
        not report["problems"] and not any("hold" in note for note in report["notes"]),
    )
    for name, calls, same in (
        (
            "an update",
            [created, {**created, "round": 6, "on_completion": "update"}],
            True,
        ),
        ("another program", history, False),
    ):
        found = tally.tally_session(
            1, base, {"SEAT": ballot}, None, [event], {"SEAT": 5}, 40, calls, same
        )["problems"]
        still_open(
            f"V2 the tally misses {name}", not any("program" in x for x in found)
        )
    without = tally.tally_session(
        1, base, {"SEAT": ballot}, None, [event], {"SEAT": 5}, 40, history, True
    )
    still_open(
        "V2 a sealed session tallied without its final file is no problem",
        not without["problems"],
    )

    class Broken:
        def health(self):
            raise error.IndexerHTTPError("rate limited", 429)

        def block_info(self, block):
            raise error.IndexerHTTPError("rate limited", 429)

    try:
        rounds = network.holdings_rounds(base, Broken(), Broken(), 99, True)
    except error.IndexerHTTPError:
        rounds = "raised"
    still_open(
        "V9 a 429 from the indexer reads as 'voting hasn't ended'",
        rounds == (None, None),
        str(rounds),
    )

    from dapp import sessions

    used = []
    with (
        mock.patch.object(sessions, "environment_variables", return_value={}),
        mock.patch.object(sessions, "algod_client"),
        mock.patch.object(sessions, "session_values", return_value=None),
        mock.patch.object(
            sessions, "admin_parameters", side_effect=lambda *a, **k: used.append(1)
        ),
        mock.patch("builtins.print"),
    ):
        sessions.show("mainnet", 1)
    still_open("V10 the read-only `show` loads the admin's key", bool(used))
else:
    line("SKIP", "copies that have to agree, and off-chain findings", "no algosdk")

deploy = (ROOT / "dapp/deploy.py").read_text()
still_open(
    "V10 the deploy has the node compile the program", "compile_program(" in deploy
)
build = (ROOT / ".github/workflows/build.yml").read_text()
still_open(
    "V10 CI compares the approval TEAL only", "VotingDApp.arc56.json" not in build
)
readme = (ROOT / "README.md").read_text()
still_open("V10 the README says nothing is deployed", "Nothing is deployed" in readme)

print(", ".join(f"{name} {count}" for name, count in COUNTS.items()))
sys.exit(1 if COUNTS["FAIL"] else 0)
