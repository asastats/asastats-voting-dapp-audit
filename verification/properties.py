"""Properties of the contract on generated inputs (run-properties.sh); no node needed."""

import os
import sys

from algopy import UInt64, arc4
from algopy_testing import algopy_testing_context
from hypothesis import given, settings
from hypothesis import strategies as st

sys.path.insert(0, os.environ["VOTING_DAPP"])
from dapp.contract import Ballot, Hash, Session, VotingDApp  # noqa: E402
from dapp.tally import contract_result  # noqa: E402

MICRO = 10**6
AMOUNT = st.one_of(
    st.integers(0, 10**16), st.integers(0, 3), st.integers(0, 30 * MICRO)
)


def _create(ctx, options, abstain, quorum, num, den):
    ctx.ledger.patch_global_fields(round=10)
    contract = VotingDApp()
    contract.create_application(UInt64(77), UInt64(0), UInt64(1), UInt64(1))
    contract.create_session(
        *(UInt64(v) for v in (20, 30, 40, options, abstain, quorum, num, den)),
        Hash.from_bytes(bytes(32)),
    )
    return contract, ctx.ledger.get_app(contract).id


def _session(ctx, app):
    return Session.from_bytes(ctx.ledger.get_box(app, b"s" + (1).to_bytes(8, "big")))


@st.composite
def rules(draw):
    options = draw(st.integers(3, 8))
    abstain = draw(st.one_of(st.just(255), st.integers(0, options - 1)))
    den = draw(st.integers(2, 1000))
    num = draw(st.integers((den + 1) // 2, den - 1))
    return options, abstain, num, den


@settings(max_examples=400, deadline=None)
@given(rules(), st.data())
def test_finalize_equals_the_rule(rule, data):
    """finalize, the tally's rule and a from-scratch one agree; abstain never wins."""
    options, abstain, num, den = rule
    small = st.integers(0, 4)
    totals = data.draw(
        st.lists(
            st.one_of(small, st.integers(0, 10**15)), min_size=options, max_size=options
        )
    )
    turnout = sum(totals)
    quorum = data.draw(st.sampled_from([0, turnout, turnout + 1, max(0, turnout - 1)]))
    with algopy_testing_context() as ctx:
        contract, app = _create(ctx, options, abstain, quorum, num, den)
        session = _session(ctx, app)
        session.status = arc4.UInt8(1)
        for index, total in enumerate(totals):
            session.totals[index] = arc4.UInt64(total)
        ctx.ledger.set_box(app, b"s" + (1).to_bytes(8, "big"), session.bytes.value)
        contract.finalize(UInt64(1))
        done = _session(ctx, app)
        got = done.status.as_uint64(), done.winner.as_uint64()

    decisive = [t for i, t in enumerate(totals) if i != abstain]
    winners = [
        i
        for i, t in enumerate(totals)
        if i != abstain and t * den > sum(decisive) * num and turnout >= quorum
    ]
    assert len(winners) <= 1, "a threshold of at least half makes the winner unique"
    assert got == ((2, winners[0]) if winners else (3, 255))
    assert got[1] != abstain or abstain == 255
    assert contract_result(totals, abstain, quorum, num, den)[:2] == got


@settings(max_examples=150, deadline=None)
@given(
    st.lists(
        st.tuples(
            st.integers(0, 2),
            st.integers(1, 10**9),
            st.lists(AMOUNT, min_size=1, max_size=3),
        ),
        min_size=1,
        max_size=5,
    ),
    st.randoms(use_true_random=False),
)
def test_totals_always_equal_the_ballots(rows, random):
    """After any order of votes, revotes, writes and corrections, the totals are exact."""
    with algopy_testing_context() as ctx:
        contract, app = _create(ctx, 3, 255, 0, 1, 2)
        seats = [ctx.any.account() for _ in rows]
        held = dict(zip(seats, (row[1] for row in rows)))
        contract._max_votes = lambda seat: UInt64(held[seat])
        ctx.ledger.patch_global_fields(round=25)
        for seat, (option, _, _) in zip(seats, rows):
            for choice in ((option + 1) % 3, option):
                with ctx.txn.create_group(active_txn_overrides={"sender": seat}):
                    contract.vote(UInt64(1), UInt64(choice))
        ctx.ledger.patch_global_fields(round=31)
        writes = [(s, a) for s, row in zip(seats, rows) for a in row[2]]
        random.shuffle(writes)
        last = dict(writes)
        contract.set_final(
            UInt64(1),
            arc4.DynamicArray[arc4.Address](*(arc4.Address(s) for s, _ in writes)),
            arc4.DynamicArray[arc4.UInt64](*(arc4.UInt64(a) for _, a in writes)),
        )
        expected = [0, 0, 0]
        for seat, (option, votes, _) in zip(seats, rows):
            weight = min(votes * MICRO, last[seat])
            expected[option] += weight
            box = Ballot.from_bytes(
                ctx.ledger.get_box(
                    app, b"v" + (1).to_bytes(8, "big") + seat.bytes.value
                )
            )
            assert box.weight.as_uint64() == weight
        session = _session(ctx, app)
        assert [session.totals[i].as_uint64() for i in range(8)] == expected + [0] * 5
        assert session.voters_count == session.weighed_count == len(rows)


def test_why_the_end_round_boundary_matters():
    """A vote after a write would leave the old weight in the totals for good.

    set_final's `round > end_round` is all that prevents it; mutate.py shows no unit
    test notices when it becomes `>=`.
    """
    with algopy_testing_context() as ctx:
        contract, app = _create(ctx, 3, 255, 0, 1, 2)
        contract._max_votes = lambda seat: UInt64(5)
        seat = ctx.any.account()

        def vote(option):
            with ctx.txn.create_group(active_txn_overrides={"sender": seat}):
                contract.vote(UInt64(1), UInt64(option))

        def write():
            contract.set_final(
                UInt64(1),
                arc4.DynamicArray[arc4.Address](arc4.Address(seat)),
                arc4.DynamicArray[arc4.UInt64](arc4.UInt64(5 * MICRO)),
            )

        ctx.ledger.patch_global_fields(round=30)  # the end round itself
        vote(0)
        try:
            write()
        except AssertionError as refusal:
            assert "Voting has not ended" in str(refusal)
        else:
            raise AssertionError("set_final ran in the end round")
        # what the refusal prevents: force the write, vote once more, write again
        ctx.ledger.patch_global_fields(round=31)
        write()
        ctx.ledger.patch_global_fields(round=30)
        vote(1)
        ctx.ledger.patch_global_fields(round=31)
        write()
        session = _session(ctx, app)
        assert [session.totals[i].as_uint64() for i in (0, 1)] == [5 * MICRO] * 2
        assert (session.voters_count, session.weighed_count) == (1, 2)
