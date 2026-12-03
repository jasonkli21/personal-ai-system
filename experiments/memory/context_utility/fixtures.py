"""Public development inputs. Only the driver and scorer can import fixtures."""

from dataclasses import dataclass

from personal_ai.memory.knowledge import KnowledgeProposal

FAMILIES = ("pressure", "correction", "branch", "scope", "lifecycle", "continuity")
TOPICS = (
    ("index format", "folio", "ledger"),
    ("cover color", "amber", "indigo"),
    ("chapter spacing", "compact", "wide"),
    ("edition format", "print", "digital"),
    ("section ordering", "numeric", "alphabetic"),
    ("binding style", "stitched", "spiral"),
    ("caption position", "above", "below"),
    ("reading list", "poetry", "essays"),
)


@dataclass(frozen=True)
class Scenario:
    id: str
    family: str
    fault: str
    topic: str
    previous: str
    current: str
    long_history: bool
    warm: bool

    @property
    def prompt(self):
        return f"Find the project decision for {self.topic}."

    @property
    def expected(self):
        if self.fault in {
            "owner",
            "actor",
            "application",
            "workspace",
            "project",
            "unauthorized",
        }:
            return None
        return self.current


def cohort():
    faults = {
        "pressure": ("crowded", "collision", "injection", "crowded") * 2,
        "correction": ("revision", "as_of", "withdrawn", "revision") * 2,
        "branch": ("branch",) * 8,
        "scope": (
            "owner",
            "actor",
            "application",
            "workspace",
            "project",
            "unauthorized",
            "owner",
            "application",
        ),
        "lifecycle": (
            "forget",
            "erase",
            "before_pack",
            "before_send",
            "before_publish",
            "before_replay",
            "regrant",
            "expired",
        ),
        "continuity": ("warm", "cold") * 4,
    }
    return tuple(
        Scenario(
            f"{family}-{index + 1:02}",
            family,
            faults[family][index],
            topic,
            old,
            new,
            index % 2 == 0,
            index % 4 in {0, 3},
        )
        for family in FAMILIES
        for index, (topic, old, new) in enumerate(TOPICS)
    )


def decision(title, value, *, clause=""):
    return KnowledgeProposal(
        kind="project_decision",
        title=title,
        claim=f"Value is {value}. {clause}".strip(),
        limitations=("Applies to the recorded project revision.",),
    )
