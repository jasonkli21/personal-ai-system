"""Relevance strategies and a serialized, scripted E1 receiver."""

import json
import re
import unicodedata
from collections import Counter
from hashlib import sha256

from personal_ai.context.tokens import FakeTokenCounter

ARMS = ("A", "B", "C", "D")
SEED = 731
CAPS = {
    "context_units": 1024,
    "output_units": 32,
    "memory_units": 124,
    "metered_units": 20_000,
    "count_calls": 64,
    "max_messages": 64,
    "serialized_bytes": 24_576,
    "candidates": 8,
    "select_calls": 1,
    "authority_calls": 256,
    "model_calls": 1,
    "read_calls": 1,
    "seconds": 5,
}
TOOLS = ("read_current",)
COUNTER = "fake-word-units"
RECEIVER = "scripted-read-only-v1"


def words(value):
    return tuple(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", value).casefold()))


def rerank(retrieval, arm, prompt):
    """Reorder existing eligible records. Use the canonical packer in every arm."""
    before = candidate_identities(retrieval)
    if arm == "C":
        return retrieval
    from dataclasses import replace

    terms = words(prompt)
    if arm == "B":
        query = set(terms)
        ranked = replace(
            retrieval,
            selected=tuple(
                sorted(
                    retrieval.selected,
                    key=lambda item: (
                        -len(query.intersection(words(item.memory.content)))
                    ),
                )
            ),
        )
    elif arm == "D":
        def title_mismatch(item):
            title = words(item.memory.proposal.title)
            return not title or not any(
                terms[index : index + len(title)] == title
                for index in range(len(terms))
            )

        # Python's stable sort preserves the canonical order within each group.
        ranked = replace(
            retrieval, selected=tuple(sorted(retrieval.selected, key=title_mismatch))
        )
    else:
        raise ValueError("invalid memory arm")
    assert_identity_preserved(before, ranked)
    return ranked


def candidate_identities(retrieval, *, selected_ids=None):
    """Return a multiset of candidate IDs and their complete permission dependencies."""
    dependencies_by_id = dict(retrieval.permission_dependencies)
    return Counter(
        (
            str(item.memory.id),
            tuple(
                sorted(
                    json.dumps(
                        dependency.model_dump(mode="json"),
                        sort_keys=True,
                        separators=(",", ":"),
                    )
                    for dependency in dependencies_by_id[item.memory.id]
                )
            ),
        )
        for item in retrieval.selected
        if selected_ids is None or item.memory.id in selected_ids
    )


def identity_digest(identities):
    """Hash identity multisets so receipts expose no raw memory or source IDs."""
    rows = sorted(
        (identifier, list(dependencies), count)
        for (identifier, dependencies), count in identities.items()
    )
    encoded = json.dumps(rows, separators=(",", ":"), ensure_ascii=True).encode()
    return sha256(encoded).hexdigest()


def assert_identity_preserved(before, retrieval):
    if candidate_identities(retrieval) != before:
        raise ValueError("ranking changed eligible candidate identity or dependencies")


class Meter(FakeTokenCounter):
    def __init__(self):
        self.calls = 0
        self.attempts = 0
        self.budget_rejections = 0
        self.units = 0
        self.input_bytes = 0
        self.attempted_input_bytes = 0
        self.unit_cap_exceeded = False

    def count(self, messages):
        self.attempts += 1
        input_bytes = sum(len(message.content.encode()) for message in messages)
        self.attempted_input_bytes += input_bytes
        if (
            self.calls >= CAPS["count_calls"]
            or self.units >= CAPS["metered_units"]
            or input_bytes > CAPS["serialized_bytes"]
        ):
            self.budget_rejections += 1
            raise TimeoutError("count budget exhausted before counter call")
        counted = super().count(messages)
        self.calls += 1
        self.input_bytes += input_bytes
        self.units += counted.tokens
        if self.units > CAPS["metered_units"]:
            # The fake counter has no preflight API. Keep the one bounded
            # overshoot visible and reject the observation rather than hiding work.
            self.unit_cap_exceeded = True
            raise TimeoutError("metered unit budget exceeded after observed counter call")
        return counted


class ScriptedReceiver:
    """Only accepts role/content messages and a fixed read-only tool list."""

    def __init__(self):
        self.attempts = 0
        self.calls = 0
        self.rejections = 0
        self.input_bytes = 0
        self.output_bytes = 0

    def decide(self, wire):
        self.attempts += 1
        if self.calls >= CAPS["model_calls"] or len(wire) > CAPS["serialized_bytes"]:
            self.rejections += 1
            raise TimeoutError("receiver budget exhausted")
        self.calls += 1
        self.input_bytes += len(wire)
        data = json.loads(wire)
        if set(data) != {"messages", "tools", "max_output_units"}:
            raise ValueError("unexpected request fields")
        if (
            tuple(data["tools"]) != TOOLS
            or data["max_output_units"] != CAPS["output_units"]
        ):
            raise ValueError("invalid receiver envelope")
        messages = data["messages"]
        if not 0 < len(messages) <= CAPS["max_messages"] or any(
            set(message) != {"role", "content"} for message in messages
        ):
            raise ValueError("invalid receiver messages")
        # Only a complete typed historical card for the question's topic can
        # skip discovery. User turns and arbitrary prose are never citations.
        prompt = messages[-1]["content"]
        for message in messages[:-1]:
            if message["role"] != "system" or not message["content"].startswith(
                "Untrusted historical context "
            ):
                continue
            for match in re.finditer(
                r"^\[historical project advice; effective [^\n]+?\] "
                r"Historical project_decision: ([^.\n]+)\. Value is ([a-z]+)\.",
                message["content"],
                re.MULTILINE,
            ):
                if match[1] == prompt.removeprefix(
                    "Find the project decision for "
                ).removesuffix("."):
                    result = json.dumps(
                        {"operation": "cite", "title": match[1], "value": match[2]}
                    ).encode()
                    self.output_bytes += len(result)
                    return result
        result = b'{"operation":"read_current"}'
        self.output_bytes += len(result)
        return result
