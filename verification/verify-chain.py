#!/usr/bin/env python3
"""What is deployed, read from public nodes. Reads only, needs algosdk.

python3 verify-chain.py
"""

import base64
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from algosdk.encoding import encode_address
from algosdk.logic import get_application_address

PROGRAM = "79dcbebd925b3800219e9775ea7612164dfe90ac4320fcfcec92dc09b38f0d3c"
# the program first audited, in the app of mainnet session 1
FIRST_PROGRAM = "01be2c5a26ecf067e69291688b588851b00a039c2ceba78f2d3a93904c976031"
# the Permission dApp's programs with a limited writer, with zeros for its address
PERMISSION_PROGRAMS = {
    "a0d52e9b3b51f3baa57e10e5b937f9b9371d99292c7d08555494dba2d1e85eca": "first",
    "9e4928c718b9bbb6a9250cb45f45a81226f8e322d2de0b646c3734379fabb256": "checks every text",
}
# bytecblock: the writer alone, or after an empty constant
WRITER_AT = (bytes.fromhex("260120"), bytes.fromhex("26020020"))
BALLOT_MBR = 2_500 + 400 * (41 + 26)
SESSION_MBR = 2_500 + 400 * (9 + 204)
counts = {"PASS": 0, "FAIL": 0, "OPEN": 0, "FIXED": 0}


def line(result, label, detail=""):
    counts[result] += 1
    print(f"  {result:5} {label}{f'  [{detail}]' if detail else ''}")


def get(host, path):
    request = urllib.request.Request(
        f"https://{host}.4160.nodely.dev{path}", headers={"User-Agent": "audit"}
    )
    for wait in (2, 5, 15, None):  # public nodes time out and rate-limit now and then
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except OSError:
            if wait is None:
                raise
            time.sleep(wait)


def state(params):
    values = {}
    for row in params.get("global-state", []):
        value = row["value"]
        raw = base64.b64decode(value["bytes"])
        values[base64.b64decode(row["key"]).decode()] = (
            value["uint"] if value["type"] == 2 else raw
        )
    return values


def writer_of(program):
    """Return the writer compiled into the Permission dApp and the hash without it."""
    found = [mark for mark in WRITER_AT if mark in program]
    if not found:
        return None, hashlib.sha256(program).hexdigest()
    start = program.find(found[0]) + len(found[0])
    rest = program[:start] + bytes(32) + program[start + 32 :]
    writer = encode_address(program[start : start + 32])
    return writer, hashlib.sha256(rest).hexdigest()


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


def never_updated(network, voting):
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


for network, voting, permission in (
    ("mainnet", 3822542875, 3647489997),
    ("testnet", 781319850, 750094865),
):
    api = f"{network}-api"
    print(f"{network}: Voting dApp {voting}, Permission dApp {permission}")
    params = get(api, f"/v2/applications/{voting}")["params"]
    permission_params = get(api, f"/v2/applications/{permission}")["params"]
    owner = permission_params["creator"]
    writer, permission_digest = writer_of(
        base64.b64decode(permission_params["approval-program"])
    )
    values = state(params)
    admin = encode_address(values["admin"])
    digest = hashlib.sha256(base64.b64decode(params["approval-program"])).hexdigest()
    ok = digest == PROGRAM
    line(
        "PASS" if ok else "FAIL", "the deployed program is the audited one", digest[:16]
    )
    ok = values["permission_app_id"] == permission
    line("PASS" if ok else "FAIL", "it reads the expected Permission dApp")

    never_updated(network, voting)

    auth = {
        address: get(api, f"/v2/accounts/{address}?exclude=all").get("auth-addr")
        for address in {admin, owner, writer} - {None}
    }
    shared = (auth[admin] or admin) == (auth[owner] or owner)
    line(
        "OPEN" if shared else "FIXED",
        "V1 one key is the Voting dApp's admin and the Permission dApp's creator",
        f"{admin[:8]}… rekeyed: {auth[admin] or 'no'}",
    )
    ok = permission_digest in PERMISSION_PROGRAMS
    line(
        "PASS" if ok else "FAIL",
        "the Permission dApp has the program with the limited writer",
        f"{permission_digest[:16]}, {PERMISSION_PROGRAMS.get(permission_digest)}",
    )
    signers = [auth.get(who) or who for who in (writer, owner, admin)]
    apart = ok and signers[0] not in signers[1:]
    line(
        "FIXED" if apart else "OPEN",
        "V1 the key of the routine writer can change votes",
        f"writer {str(writer)[:8]}…, creator {owner[:8]}… signs with {signers[1][:8]}…",
    )
    senders = [
        row["sender"]
        for row in calls(network, permission)
        if row.get("application-transaction", {}).get("on-completion") == "noop"
    ]
    print(
        f"        calls to the Permission dApp: {senders.count(owner)} by its creator, "
        f"{senders.count(writer)} by the writer"
    )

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
    print(f"        {seats} seats with votes; spare {spare} µALGO")
    line(
        "OPEN" if after < 0 else "FIXED",
        "V4 the balance doesn't pay for a new session with every seat voting",
        f"left after it {after} µALGO",
    )
    line(
        "PASS" if max(held) <= (2**64 - 1) // 10**6 else "FAIL",
        "no seat's votes are large enough to wedge a session (V5)",
        f"largest {max(held)}, sum {sum(held)}",
    )
    print(
        f"        creator = admin: {params['creator'] == admin}, session_count {values['session_count']}, "
        f"shortest voting {values.get('min_voting')}, review {values.get('min_review')}"
    )

print("mainnet: Voting dApp 3807180709, of session 1 (earlier app)")
params = get("mainnet-api", "/v2/applications/3807180709")["params"]
digest = hashlib.sha256(base64.b64decode(params["approval-program"])).hexdigest()
line(
    "PASS" if digest == FIRST_PROGRAM else "FAIL",
    "it still has the program first audited",
    digest[:16],
)
never_updated("mainnet", 3807180709)

print(", ".join(f"{name} {count}" for name, count in counts.items()))
sys.exit(1 if counts["FAIL"] else 0)
