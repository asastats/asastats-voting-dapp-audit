"""Attacks on the compiled Voting dApp, on a throwaway node (see run-attacks.sh).

A test named `refused` passes when the contract refuses. One named `weakness` passes
when the weakness in the finding it names is REAL: after a fix it must fail.
"""

import base64
import os
import re
import sys

import pytest

sys.path.insert(0, os.environ["VOTING_DAPP"])

from algosdk import transaction  # noqa: E402
from algosdk.atomic_transaction_composer import AtomicTransactionComposer  # noqa: E402
from algosdk.encoding import decode_address  # noqa: E402
from algosdk.error import AlgodHTTPError  # noqa: E402
from algosdk.logic import get_application_address  # noqa: E402
from algosdk.v2client.models import SimulateRequest  # noqa: E402

import dapp.network as network  # noqa: E402
from dapp.helpers import (
    ballot_box_name,
    compile_program,
    session_box_name,
)  # noqa: E402
from dapp.network import (  # noqa: E402
    create_session,
    finalize,
    seal_final,
    session_ballots,
    session_values,
    set_final,
)
from dapp.tally import RETURN_PREFIX, decode_voted, tally_session  # noqa: E402
from dapp.tests.test_integration import (  # noqa: E402,F401
    FINAL_HASH,
    MICRO,
    MIN_REVIEW,
    PROPOSAL_HASH,
    _account,
    _advance_past_review,
    _advance_to,
    _parameters,
    _send,
    _set_votes,
    algorand,
    deployment,
)

U64 = 2**64 - 1
# seal_final's `written_round + min_review` assert, as the node words it
UNDER_REVIEW = r"opcodes=\+; >=; assert"


def _balance(d):
    info = d.algod.account_info(get_application_address(d.app_id))
    return info["amount"], info["min-balance"]


def _pay(d, account, receiver, amount):
    _send(
        d.algod,
        transaction.PaymentTxn(
            account.address, d.algod.suggested_params(), receiver, amount
        ),
        account,
    )


def _method(d, atc, method, args, boxes, parameters=None, sp=None):
    parameters = parameters or d.parameters
    atc.add_method_call(
        app_id=d.app_id,
        method=parameters["contract"].get_method_by_name(method),
        sender=parameters["sender"],
        sp=sp or d.algod.suggested_params(),
        signer=parameters["signer"],
        method_args=args,
        boxes=[(d.app_id, name) for name in boxes],
    )
    return atc


def _budget(d, atc):
    return atc.simulate(
        d.algod, SimulateRequest(txn_groups=[], extra_opcode_budget=0)
    ).simulate_response["txn-groups"][0]["app-budget-consumed"]


def _any_votes(d, votes):
    """Put a program in the Permission dApp's place that answers `votes` for everybody.

    The real one can't hold such a number any more: votes are their documents' sum.
    """
    answer = f"byte 0x{(RETURN_PREFIX + votes.to_bytes(8, 'big')).hex()}\nlog\n"
    source = f"#pragma version 11\n{answer}pushint 1\n".encode()
    program = compile_program(d.algod, source)
    params = d.algod.suggested_params()
    sender = d.admin.address
    txn = transaction.ApplicationUpdateTxn(sender, params, d.permission_id, program, program)
    _send(d.algod, txn, d.admin)


@pytest.fixture()
def d(deployment):  # noqa: F811
    return deployment


class TestRefused:
    def test_refused_fee_is_never_taken_from_the_application(self, d):
        seat = d.seat(5)
        sid, start, *_ = d.session()
        _advance_to(d.algod, d.admin, start)
        before = _balance(d)[0]
        d.vote(seat, sid, 0)
        assert _balance(d)[0] == before
        # a caller paying one minimum fee does not get the inner call for free
        sp = d.algod.suggested_params()
        sp.flat_fee, sp.fee = True, 1000
        atc = AtomicTransactionComposer()
        parameters = _parameters(seat)
        atc.add_method_call(
            app_id=d.app_id,
            method=parameters["contract"].get_method_by_name("vote"),
            sender=seat.address,
            sp=sp,
            signer=parameters["signer"],
            method_args=[sid, 1],
            foreign_apps=[d.permission_id],
            boxes=[
                (d.app_id, session_box_name(sid)),
                (d.app_id, ballot_box_name(sid, seat.address)),
                (d.permission_id, decode_address(seat.address)),
            ],
        )
        with pytest.raises(AlgodHTTPError, match="fee"):
            atc.execute(d.algod, 4)
        assert _balance(d)[0] == before

    def test_refused_one_seat_is_one_voter_however_often_it_votes(self, d):
        seat = d.seat(5)
        sid, start, *_ = d.session(length=20)
        _advance_to(d.algod, d.admin, start)
        for option in (0, 1, 2, 0):
            d.vote(seat, sid, option)
        assert session_values(d.algod, d.app_id, sid)["voters_count"] == 1
        assert len(session_ballots(d.algod, d.app_id, sid)) == 1

    def test_refused_duplicate_seat_in_one_set_final_is_not_double_counted(self, d):
        seat = d.seat(5)
        sid, start, end, _ = d.session()
        _advance_to(d.algod, d.admin, start)
        d.vote(seat, sid, 1)
        _advance_to(d.algod, d.admin, end + 1)
        boxes = [session_box_name(sid), ballot_box_name(sid, seat.address)]
        args = [sid, [seat.address] * 3, [4 * MICRO, 1 * MICRO, 3 * MICRO]]
        _method(d, AtomicTransactionComposer(), "set_final", args, boxes).execute(
            d.algod, 4
        )
        session = session_values(d.algod, d.app_id, sid)
        assert session["totals"] == [0, 3 * MICRO, 0]
        assert session["weighed_count"] == 1

    def test_refused_amount_above_the_votes_cap(self, d):
        seat = d.seat(5)
        sid, start, end, _ = d.session()
        _advance_to(d.algod, d.admin, start)
        d.vote(seat, sid, 0)
        _advance_to(d.algod, d.admin, end + 1)
        set_final(d.algod, d.app_id, d.parameters, sid, {seat.address: U64})
        assert session_values(d.algod, d.app_id, sid)["totals"][0] == 5 * MICRO

    def test_refused_sessions_do_not_touch_each_other(self, d):
        seat = d.seat(5)
        one, start, end, _ = d.session(lead=20, length=30)
        two, *_ = d.session(lead=18, length=30)
        _advance_to(d.algod, d.admin, start + 2)
        d.vote(seat, one, 0)
        d.vote(seat, two, 1)
        _advance_to(d.algod, d.admin, end + 2)
        set_final(d.algod, d.app_id, d.parameters, one, {seat.address: 2 * MICRO})
        assert session_values(d.algod, d.app_id, two)["totals"] == [0, 0, 0]
        assert not session_ballots(d.algod, d.app_id, two)[seat.address]["weighed"]

    def test_refused_seal_while_one_voter_is_unweighed(self, d):
        seats = [d.seat(5) for _ in range(2)]
        sid, start, _, seal = d.session()
        _advance_to(d.algod, d.admin, start)
        for seat in seats:
            d.vote(seat, sid, 0)
        _advance_to(d.algod, d.admin, seal)
        set_final(d.algod, d.app_id, d.parameters, sid, {seats[0].address: 1})
        _advance_past_review(d, sid)
        with pytest.raises(AlgodHTTPError, match="Every voter needs"):
            seal_final(d.algod, d.app_id, d.parameters, sid, FINAL_HASH)

    def test_refused_a_method_call_with_any_other_on_completion(self, d):
        selector = (
            d.parameters["contract"].get_method_by_name("finalize").get_selector()
        )
        for oc in (
            1,
            2,
            4,
            5,
        ):  # OptIn, CloseOut, Update, Delete: by the admin, with args
            txn = transaction.ApplicationCallTxn(
                d.admin.address,
                d.algod.suggested_params(),
                d.app_id,
                oc,
                app_args=[selector, bytes(8)],
                approval_program=d.programs[0] if oc == 4 else None,
                clear_program=d.programs[1] if oc == 4 else None,
            )
            with pytest.raises(AlgodHTTPError):
                _send(d.algod, txn, d.admin)
        d.algod.application_info(d.app_id)

    def test_refused_every_call_fits_the_opcode_budget(self, d):
        seat = d.seat(5)
        sid, start, _, seal = d.session(options_count=8)
        _advance_to(d.algod, d.admin, start)
        d.vote(seat, sid, 7)
        _advance_to(d.algod, d.admin, seal)
        set_final(d.algod, d.app_id, d.parameters, sid, {seat.address: 3 * MICRO})
        _advance_past_review(d, sid)
        seal_final(d.algod, d.app_id, d.parameters, sid, FINAL_HASH)
        atc = _method(
            d, AtomicTransactionComposer(), "finalize", [sid], [session_box_name(sid)]
        )
        used = _budget(d, atc)
        print("finalize with 8 options:", used)
        assert used <= 700
        finalize(d.algod, d.app_id, d.parameters, sid)
        assert session_values(d.algod, d.app_id, sid)["winner"] == 7

    def test_refused_V2_the_tally_reports_a_program_update(self, d, monkeypatch):
        """The admin swaps the program, flips a governor's ballot, swaps it back."""
        events, real = [], network._call

        def recording(*args, **kwargs):
            result = real(*args, **kwargs)
            info = result.tx_info
            for log in info.get("logs", []):
                event = decode_voted(base64.b64decode(log))
                if event:
                    events.append(
                        {**event, "round": info["confirmed-round"], "txid": "x"}
                    )
            return result

        monkeypatch.setattr(network, "_call", recording)
        victim = d.seat(10)
        sid, start, end, seal = d.session(length=20)
        created = d.algod.status()["last-round"]
        _advance_to(d.algod, d.admin, start)
        d.vote(victim, sid, 0)

        evil = compile_program(
            d.algod,
            b"#pragma version 11\ntxn OnCompletion\npushint 4\n==\nbnz ok\n"
            b"txna ApplicationArgs 0\ntxna ApplicationArgs 1\nbox_put\n"
            b"txna ApplicationArgs 2\nlog\nok:\npushint 1\nreturn",
        )
        clear = d.programs[1]

        updates = []

        def update(program):
            info = _send(
                d.algod,
                transaction.ApplicationUpdateTxn(
                    d.admin.address,
                    d.algod.suggested_params(),
                    d.app_id,
                    program,
                    clear,
                ),
                d.admin,
            )
            updates.append(info["confirmed-round"])

        update(evil)
        name = ballot_box_name(sid, victim.address)
        max_votes = (10).to_bytes(8, "big")
        log = (
            bytes.fromhex("61142612")
            + sid.to_bytes(8, "big")
            + decode_address(victim.address)
            + b"\x01"
            + max_votes
        )
        info = _send(
            d.algod,
            transaction.ApplicationNoOpTxn(
                d.admin.address,
                d.algod.suggested_params(),
                d.app_id,
                app_args=[name, b"\x01" + max_votes + bytes(17), log],
                boxes=[(d.app_id, name)],
            ),
            d.admin,
        )
        events.append(
            {**decode_voted(log), "round": info["confirmed-round"], "txid": "y"}
        )
        update(d.programs[0])

        _advance_to(d.algod, d.admin, seal)
        amounts = {victim.address: 10 * MICRO}
        set_final(d.algod, d.app_id, d.parameters, sid, amounts)
        _advance_past_review(d, sid)
        seal_final(d.algod, d.app_id, d.parameters, sid, FINAL_HASH)
        finalize(d.algod, d.app_id, d.parameters, sid)
        session = session_values(d.algod, d.app_id, sid)
        assert session["winner"] == 1, "the governor voted for option 0"
        # as tally.app_history returns them; the private node has no indexer
        history = [
            {
                "round": round_,
                "txid": "u",
                "on_completion": kind,
                "args": [],
                "logs": logs,
            }
            for round_, kind, logs in [
                (created, "noop", [RETURN_PREFIX + sid.to_bytes(8, "big")])
            ]
            + [(round_, "update", []) for round_ in updates]
        ]
        report = tally_session(
            sid,
            session,
            session_ballots(d.algod, d.app_id, sid),
            {
                "amounts": amounts,
                "hash": FINAL_HASH.hex(),
                "rounds": (1, 2),
                "file_rounds": (1, 2),
                "wallet_problems": [],
                "elsewhere": [],
            },
            events,
            {victim.address: 10},
            seal + 1,
            history,
            True,  # the program is the audited one again
        )
        assert len(report["problems"]) == 2
        assert all("during the session" in text for text in report["problems"])

    def test_refused_V3_amounts_change_in_the_group_that_seals_them(self, d):
        yes, no = d.seat(10), d.seat(10)
        sid, start, end, seal = d.session()
        _advance_to(d.algod, d.admin, start)
        d.vote(yes, sid, 0)
        d.vote(no, sid, 1)
        _advance_to(d.algod, d.admin, end + 1)
        reviewed = {yes.address: 9 * MICRO, no.address: 4 * MICRO}
        set_final(d.algod, d.app_id, d.parameters, sid, reviewed)
        _advance_to(d.algod, d.admin, seal)  # the review is over
        sbox = session_box_name(sid)
        atc = AtomicTransactionComposer()
        _method(
            d,
            atc,
            "set_final",
            [sid, [yes.address], [1]],
            [sbox, ballot_box_name(sid, yes.address)],
        )
        _method(d, atc, "seal_final", [sid, FINAL_HASH], [sbox])
        _method(d, atc, "finalize", [sid], [sbox])
        with pytest.raises(AlgodHTTPError, match=UNDER_REVIEW):
            atc.execute(d.algod, 4)
        seal_final(d.algod, d.app_id, d.parameters, sid, FINAL_HASH)
        finalize(d.algod, d.app_id, d.parameters, sid)
        assert session_values(d.algod, d.app_id, sid)["winner"] == 0

    def test_refused_V3_a_late_write_waits_the_whole_review(self, d):
        seat = d.seat(10)
        sid, start, _, seal = d.session()
        _advance_to(d.algod, d.admin, start)
        d.vote(seat, sid, 0)
        _advance_to(d.algod, d.admin, seal)
        set_final(d.algod, d.app_id, d.parameters, sid, {seat.address: 1})
        written = session_values(d.algod, d.app_id, sid)["written_round"]
        # simulated in the round after the latest one, so up to written + 1
        atc = _method(
            d,
            AtomicTransactionComposer(),
            "seal_final",
            [sid, FINAL_HASH],
            [session_box_name(sid)],
        )
        refused = 0
        while d.algod.status()["last-round"] + 1 < written + MIN_REVIEW:
            result = atc.clone().simulate(d.algod)
            assert re.search(UNDER_REVIEW, result.failure_message)
            refused += 1
            _advance_to(d.algod, d.admin, d.algod.status()["last-round"] + 2)
        assert refused >= 1
        seal_final(d.algod, d.app_id, d.parameters, sid, FINAL_HASH)
        with pytest.raises(AlgodHTTPError, match="sealed"):
            set_final(d.algod, d.app_id, d.parameters, sid, {seat.address: 2})

    @pytest.mark.parametrize("votes", [U64 // MICRO, U64 // MICRO + 1, U64])
    def test_refused_V5_oversize_votes_do_not_wedge_the_session(self, d, votes):
        seat = d.seat(1)
        _any_votes(d, votes)
        sid, start, _, seal = d.session()
        _advance_to(d.algod, d.admin, start)
        d.vote(seat, sid, 0)
        _advance_to(d.algod, d.admin, seal)
        for amount in (0, U64, 1):
            set_final(d.algod, d.app_id, d.parameters, sid, {seat.address: amount})
            weight = session_values(d.algod, d.app_id, sid)["totals"][0]
            assert weight == min(amount, votes * MICRO)
        _advance_past_review(d, sid)
        seal_final(d.algod, d.app_id, d.parameters, sid, FINAL_HASH)

    def test_refused_V6_a_momentary_vote_or_review(self, d):
        now = d.algod.status()["last-round"]
        for rounds, message in (
            ((now + 4, now + 5, now + 9), "Voting is too short"),
            ((now + 4, now + 9, now + 10), "Review is too short"),
        ):
            with pytest.raises(AlgodHTTPError, match=message):
                create_session(d.algod, d.app_id, d.parameters, *rounds, PROPOSAL_HASH)

    def test_refused_V7_deleting_the_app(self, d):
        with pytest.raises(AlgodHTTPError):
            _send(
                d.algod,
                transaction.ApplicationDeleteTxn(
                    d.admin.address, d.algod.suggested_params(), d.app_id
                ),
                d.admin,
            )
        assert d.algod.application_info(d.app_id)["id"] == d.app_id


class TestWeakness:
    def test_weakness_V4_an_empty_account_turns_voters_away(self, d):
        # a second app funded for one session box and exactly two ballots
        from dapp.helpers import ARTIFACTS, DAPP_NAME, read_json
        from dapp.network import create_app

        d.app_id, _ = create_app(
            d.algod,
            d.parameters,
            *d.programs,
            read_json(ARTIFACTS / f"{DAPP_NAME}.arc56.json"),
            d.permission_id,
            0,
            2,
            MIN_REVIEW,
        )
        address = get_application_address(d.app_id)
        _pay(d, d.admin, address, 100_000 + 87_700 + 2 * 29_300)
        seats = [d.seat(5) for _ in range(3)]
        sid, start, *_ = d.session()
        assert _balance(d)[1] == 187_700
        _advance_to(d.algod, d.admin, start)
        d.vote(seats[0], sid, 0)
        d.vote(seats[1], sid, 0)
        with pytest.raises(AlgodHTTPError, match="balance"):
            d.vote(seats[2], sid, 1)
        _pay(d, seats[2], address, 29_300)  # anybody can repair it
        d.vote(seats[2], sid, 1)
        assert session_values(d.algod, d.app_id, sid)["voters_count"] == 3

    def test_weakness_V6_nothing_forces_the_admin_to_finish(self, d):
        seat = d.seat(5)
        sid, start, _, seal = d.session()
        _advance_to(d.algod, d.admin, start)
        d.vote(seat, sid, 0)
        _advance_to(d.algod, d.admin, seal + 200)
        for call in (
            lambda p: set_final(d.algod, d.app_id, p, sid, {seat.address: 1}),
            lambda p: seal_final(d.algod, d.app_id, p, sid, FINAL_HASH),
            lambda p: finalize(d.algod, d.app_id, p, sid),
        ):
            with pytest.raises(AlgodHTTPError):
                call(_parameters(seat))
        assert session_values(d.algod, d.app_id, sid)["status"] == 0

    def test_weakness_V8_a_seat_losing_its_votes_cannot_change_its_ballot(self, d):
        seat = d.seat(5)
        sid, start, *_ = d.session(length=20)
        _advance_to(d.algod, d.admin, start)
        d.vote(seat, sid, 0)
        _set_votes(d, seat, 0)
        with pytest.raises(AlgodHTTPError, match="Seat has no votes"):
            d.vote(seat, sid, 1)
        assert session_ballots(d.algod, d.app_id, sid)[seat.address]["max_votes"] == 5
