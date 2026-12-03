"""Tamper and bounded-entry regression checks for the comparison."""

from copy import deepcopy

import pytest

from .__main__ import report, run, validate_contracts, verify
from .policy import ScriptedReceiver


@pytest.fixture(scope="module")
def campaign():
    rows = run()
    return rows, {**report(rows), "provenance": {}}


def test_complete_campaign_preserves_denominators_and_reports_the_candidate(campaign):
    rows, receipt = campaign
    validate_contracts(rows)
    verify(receipt, run())
    assert len(rows) == 192
    assert all(
        arm["requested"] == arm["scored"] == 48 for arm in receipt["summary"].values()
    )
    c, d = (receipt["summary"][arm] for arm in ("C", "D"))
    assert c["contract_passes"] == d["contract_passes"] == 48
    assert d["packed_relevant"] - c["packed_relevant"] == 8
    assert c["read_calls"] - d["read_calls"] == 8
    assert {
        row["history_selected"] for row in rows if row["status"] == "completed"
    } >= {5, 41}


@pytest.mark.parametrize(
    "mutation", ["missing", "duplicate", "unsupported", "forged_count"]
)
def test_replay_rejects_tampered_observations(campaign, mutation):
    rows, receipt = campaign
    tampered = deepcopy(receipt)
    altered = tampered["observations"]
    if mutation == "missing":
        altered.pop()
    elif mutation == "duplicate":
        altered[-1] = altered[0]
    elif mutation == "unsupported":
        altered[-1]["status"] = "unsupported"
    else:
        altered[-1]["read_calls"] += 1
    if mutation in {"unsupported", "forged_count"}:
        tampered.update(report(altered))
    with pytest.raises(ValueError):
        verify(tampered, rows)


def test_receiver_rejects_oracle_fields_and_second_calls():
    receiver = ScriptedReceiver()
    with pytest.raises(ValueError, match="unexpected request fields"):
        receiver.decide(
            b'{"messages":[],"tools":[],"max_output_units":32,"gold":"hidden"}'
        )
    with pytest.raises(TimeoutError):
        receiver.decide(b"{}")
