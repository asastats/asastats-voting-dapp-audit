#!/usr/bin/env python3
"""What is deployed, read from public nodes. Reads only, needs algosdk.

python3 verify-chain.py     # VOTING_APP=<id> to point at a newer mainnet app
"""

import base64
import hashlib
import json
import os
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from algosdk.encoding import encode_address
from algosdk.logic import get_application_address

PROGRAM = "01be2c5a26ecf067e69291688b588851b00a039c2ceba78f2d3a93904c976031"
BALLOT_MBR = 2_500 + 400 * (41 + 26)
SESSION_MBR = 2_500 + 400 * (9 + 196)
counts = {"PASS": 0, "FAIL": 0, "OPEN": 0, "FIXED": 0}


def line(result, label, detail=""):
    counts[result] += 1
    print(f"  {result:5} {label}{f'  [{detail}]' if detail else ''}")


def get(host, path):
    request = urllib.request.Request(
        f"https://{host}.4160.nodely.dev{path}", headers={"User-Agent": "audit"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def state(params):
    values = {}
    for row in params.get("global-state", []):
        value = row["value"]
        raw = base64.b64decode(value["bytes"])
        values[base64.b64decode(row["key"]).decode()] = (
            value["uint"] if value["type"] == 2 else raw
        )
    return values


def calls(network, app_id):
    rows, token = [], ""
    while True:
        page = get(
            f"{network}-idx",
            f"/v2/transactions?application-id={app_id}&limit=1000"
            + (f"&next={token}" if token else ""),
        )
        rows += page["transactions"]
        token = page.get("next-token")
        if not token or not page["transactions"]:
            return rows


for network, voting, permission in (
    ("mainnet", int(os.environ.get("VOTING_APP", 3807180709)), 3647489997),
    ("testnet", 777468304, 750094865),
):
    api = f"{network}-api"
    print(f"{network}: Voting dApp {voting}, Permission dApp {permission}")
    params = get(api, f"/v2/applications/{voting}")["params"]
    owner = get(api, f"/v2/applications/{permission}")["params"]["creator"]
    values = state(params)
    admin = encode_address(values["admin"])
    digest = hashlib.sha256(base64.b64decode(params["approval-program"])).hexdigest()
    ok = digest == PROGRAM
    line(
        "PASS" if ok else "FAIL", "the deployed program is the audited one", digest[:16]
    )
    ok = values["permission_app_id"] == permission
    line("PASS" if ok else "FAIL", "it reads the expected Permission dApp")

    history = calls(network, voting)
    changed = [
        row["id"]
        for row in history
        if row.get("application-transaction", {}).get("on-completion")
        in ("update", "delete")
    ]
    line(
        "PASS" if not changed else "FAIL",
        "it was never updated",
        f"{len(history)} txns",
    )

    auth = {
        address: get(api, f"/v2/accounts/{address}?exclude=all").get("auth-addr")
        for address in {admin, owner}
    }
    shared = (auth[admin] or admin) == (auth[owner] or owner)
    line(
        "OPEN" if shared else "FIXED",
        "V1 one key is the Voting dApp's admin and the Permission dApp's creator",
        f"{admin[:8]}… rekeyed: {auth[admin] or 'no'}",
    )
    writes = [
        row
        for row in calls(network, permission)
        if row["sender"] == owner
        and row.get("application-transaction", {}).get("on-completion") == "noop"
    ]
    print(f"        that account made {len(writes)} calls to the Permission dApp")

    account = get(api, f"/v2/accounts/{get_application_address(voting)}?exclude=all")
    spare = account["amount"] - account["min-balance"]
    boxes = get(api, f"/v2/applications/{permission}/boxes")["boxes"]

    def votes(box):
        name = urllib.parse.quote("b64:" + box["name"])
        value = base64.b64decode(
            get(api, f"/v2/applications/{permission}/box?name={name}")["value"]
        )
        return int.from_bytes(base64.b64decode(value[:12])[:8], "big")

    with ThreadPoolExecutor(4) as executor:
        held = list(executor.map(votes, boxes))
    seats = sum(1 for amount in held if amount)
    after = spare - seats * BALLOT_MBR - SESSION_MBR
    print(
        f"        {seats} seats with votes; spare {spare} µALGO pays for "
        f"{spare // BALLOT_MBR} ballots; after a full session and the next session's "
        f"box, {max(0, after) // BALLOT_MBR} ballots"
    )
    line(
        "OPEN" if after < seats * BALLOT_MBR else "FIXED",
        "V4 the balance doesn't cover this session and the next with every seat voting",
    )
    line(
        "PASS" if max(held) <= (2**64 - 1) // 10**6 else "FAIL",
        "no seat's votes are large enough to wedge a session (V5)",
        f"largest {max(held)}, sum {sum(held)}",
    )
    print(
        f"        creator = admin: {params['creator'] == admin}, sessions {values['session_count']}"
    )

print(", ".join(f"{name} {count}" for name, count in counts.items()))
sys.exit(1 if counts["FAIL"] else 0)
