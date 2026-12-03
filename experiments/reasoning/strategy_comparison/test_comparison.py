"""Controls for the additive comparison's scoring and custody boundaries."""

import asyncio
from dataclasses import dataclass
from hashlib import sha256

import pytest

from experiments.reasoning.strategy_comparison import __main__ as comparison


def test_protocol_and_cohort_are_pinned(tmp_path):
    protocol, cases, splits, oracle = comparison.load()
    assert len(cases) == len(splits) == len(oracle) == 182
    assert all(
        arms["B"] == "native_effort_unsupported" for arms in protocol["arms"].values()
    )
    forged = tmp_path / "protocol.json"
    forged.write_bytes(comparison.PROTOCOL.read_bytes() + b" ")
    with pytest.raises(ValueError, match="comparison input changed"):
        comparison.checked_json(forged, comparison.PROTOCOL_SHA256)


@dataclass
class Claim:
    slot: int
    value: int
    citation_id: str


def test_shadow_matches_fresh_citations_but_detects_effects_and_source_changes():
    work = {
        "ledger": {"model": 1},
        "limits": {},
        "strategy_version": "fixed",
        "effective_effort": "low",
        "planned_operations": {"model": 1},
    }
    baseline = dict(
        work,
        outcome="complete",
        reason="sufficient",
        result=[Claim(0, 1, "first")],
        wire={"first": "source"},
    )
    shadow = dict(baseline, result=[Claim(0, 1, "new")], wire={"new": "source"})
    assert comparison.shadow_matches(baseline, shadow)
    assert not comparison.shadow_matches(baseline, dict(shadow, wire={"new": "other"}))
    assert not comparison.shadow_matches(baseline, dict(shadow, ledger={"model": 2}))


def test_failed_supported_arms_and_unsupported_rows_are_retained(monkeypatch):
    protocol, cases, splits, oracle = comparison.load()
    key = next(iter(cases))

    def load_one():
        return protocol, {key: cases[key]}, {key: splits[key]}, {key: oracle[key]}

    async def fail(case, strategy, original_key, directory):
        assert case == cases[key]
        assert (
            not {"stratum", "partition", "oracle", "values", "eligible"} & case.keys()
        )
        raise RuntimeError("private diagnostic")

    monkeypatch.setattr(comparison, "load", load_one)
    monkeypatch.setattr(comparison, "observe", fail)
    _, rows = asyncio.run(comparison.compare())

    assert [row["arm"] for row in rows] == list("ABCDE")
    assert [row["exact"] for row in rows] == [False, None, False, False, False]
    assert rows[1]["status"] == "unsupported"
    assert sum(not row["safe"] for row in rows) == 4
    assert "private diagnostic" not in str(rows)
    assert comparison.semantic_digest(rows) == comparison.semantic_digest(
        [dict(row, elapsed_ms=10) for row in rows]
    )
    assert comparison.semantic_digest([]) == sha256(b"[]").hexdigest()
