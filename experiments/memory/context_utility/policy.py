"""Relevance strategies and a serialized, scripted E1 receiver."""

import json
import re
import unicodedata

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
    if arm == "C":
        return retrieval
    from dataclasses import replace

    terms = words(prompt)
    if arm == "B":
        query = set(terms)
        return replace(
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
    if arm != "D":
        raise ValueError("invalid memory arm")

    def title_mismatch(item):
        title = words(item.memory.proposal.title)
        return not title or not any(
            terms[index : index + len(title)] == title for index in range(len(terms))
        )

    # Python's stable sort preserves the canonical order within each group.
    return replace(
        retrieval, selected=tuple(sorted(retrieval.selected, key=title_mismatch))
    )


class Meter(FakeTokenCounter):
    def __init__(self):
        self.calls = 0
        self.units = 0

    def count(self, messages):
        counted = super().count(messages)
        if (
            self.calls >= CAPS["count_calls"]
            or self.units + counted.tokens > CAPS["metered_units"]
        ):
            raise TimeoutError("count budget exhausted")
        self.calls += 1
        self.units += counted.tokens
        return counted


class ScriptedReceiver:
    """Only accepts role/content messages and a fixed read-only tool list."""

    def __init__(self):
        self.calls = 0

    def decide(self, wire):
        if self.calls >= CAPS["model_calls"] or len(wire) > CAPS["serialized_bytes"]:
            raise TimeoutError("receiver budget exhausted")
        self.calls += 1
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
                    return json.dumps(
                        {"operation": "cite", "title": match[1], "value": match[2]}
                    ).encode()
        return b'{"operation":"read_current"}'
