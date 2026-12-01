"""Redacted capability status for the private fixture compositions."""

from dataclasses import dataclass
from typing import Literal

from personal_ai.reasoning.policy import Effort

from .owner_policy import RouteClass


@dataclass(frozen=True, slots=True)
class FixtureCapabilityStatus:
    route_class: RouteClass
    model: str
    status: Literal["requires_preflight", "owner_confirmation_required"]
    requested_effort: Effort | None = None
    effective_effort: Effort | None = None
    estimated_input_tokens: int | None = None
    input_ceiling_tokens: int | None = None

    @property
    def effort_status(self) -> Literal["direct", "unsupported", "mapped"]:
        if self.effective_effort is not None:
            return "mapped"
        return "unsupported" if self.requested_effort is not None else "direct"
