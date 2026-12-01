"""Exact installed capability proof. No real native mappings are registered."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from personal_ai.reasoning.policy import EFFORTS, Effort
from personal_ai.routing.contracts import EndpointOperation, EndpointProfile


@dataclass(frozen=True, slots=True)
class NativeSetting:
    effort: Effort
    wire_value: str
    minimum_output_tokens: int


@dataclass(frozen=True, slots=True)
class NativeReasoningCapability:
    profile: EndpointProfile
    sdk_id: str
    operation: EndpointOperation
    version: str
    evidence: str
    settings: tuple[NativeSetting, ...]
    valid_until: datetime | None = None
    observed_at: datetime | None = None

    def resolve(self, profile, sdk_id, operation, ceiling, output_tokens, *, now=None):
        now = datetime.now(UTC) if now is None else now
        if (
            not profile.enabled
            or profile != self.profile
            or sdk_id != self.sdk_id
            or operation != self.operation
            or operation not in profile.capabilities
            or not self.version or len(self.version) > 200
            or not self.evidence or len(self.evidence) > 200
            or ceiling not in EFFORTS
            or type(output_tokens) is not int or output_tokens < 1
            or (profile.max_output_tokens is not None and output_tokens > profile.max_output_tokens)
            or not isinstance(now, datetime) or now.utcoffset() is None
            or (self.valid_until is None and profile.execution_mode != "LOCAL_ONLY")
            or (self.valid_until is not None and (
                not isinstance(self.valid_until, datetime)
                or self.valid_until.utcoffset() is None or now >= self.valid_until
            ))
            or (self.observed_at is not None and (
                not isinstance(self.observed_at, datetime)
                or self.observed_at.utcoffset() is None or self.observed_at > now
                or (self.valid_until is not None
                    and self.valid_until - self.observed_at > timedelta(minutes=5))
            ))
            or (profile.execution_mode != "LOCAL_ONLY" and self.observed_at is None)
            or len(self.settings) > len(EFFORTS)
            or any(
                type(setting) is not NativeSetting
                or setting.effort not in EFFORTS
                or not setting.wire_value or len(setting.wire_value) > 200
                or type(setting.minimum_output_tokens) is not int
                or setting.minimum_output_tokens < 1
                for setting in self.settings
            )
            or len({setting.effort for setting in self.settings}) != len(self.settings)
            or len({setting.wire_value for setting in self.settings}) != len(self.settings)
        ):
            return None
        eligible = (
            setting for setting in self.settings
            if EFFORTS.index(setting.effort) <= EFFORTS.index(ceiling)
            and setting.minimum_output_tokens <= output_tokens
        )
        return max(eligible, key=lambda setting: EFFORTS.index(setting.effort), default=None)


def resolve_native(profile, sdk_id, operation, ceiling, output_tokens, *, capabilities=(), now=None):
    """Exact match only. Ambiguous evidence confers no authority."""
    if profile is None:
        return None
    matches = [
        capability for capability in capabilities
        if (capability.profile, capability.sdk_id, capability.operation)
        == (profile, sdk_id, operation)
    ]
    if len(matches) != 1:
        return None
    (capability,) = matches
    setting = capability.resolve(profile, sdk_id, operation, ceiling, output_tokens, now=now)
    return (capability.version, setting) if setting is not None else None
