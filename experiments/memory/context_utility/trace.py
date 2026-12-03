"""Content-free E1 traces through ordinary chat and the installed consumer framing."""

import argparse
import asyncio
import json
import os
from collections import Counter
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

from personal_ai.api.chat_stream import sse_frames
from personal_ai.applications.contracts import ApplicationContextRequest
from personal_ai.applications.registry import default_application_registry
from personal_ai.auth.scope import RequestScope
from personal_ai.context import ContextAssembler
from personal_ai.context.tokens import FakeTokenCounter
from personal_ai.contracts.execution import ContinuationRequest
from personal_ai.entities import Conversation, Message
from personal_ai.evaluation.knowledge_runtime import request
from personal_ai.evaluation.memory_longitudinal.driver import SyntheticSettings
from personal_ai.llm import FakeLLMClient
from personal_ai.llm.disclosure import revalidate_disclosure
from personal_ai.services import ChatTurnService
from personal_ai.storage import (
    InMemoryConversationRepository,
    InMemoryMessageRepository,
)

from .__main__ import provenance


class TraceAssembler(ContextAssembler):
    def assemble(self, *args, **kwargs):
        packed = super().assemble(*args, **{**kwargs, "emit_manifest": False})
        self.observed = packed.manifest
        return packed


class Receiver(FakeLLMClient):
    async def stream_events(self, *args, **kwargs):
        revalidate_disclosure()
        async for event in super().stream_events(*args, **kwargs):
            yield event


async def run_trace(definition, parse_frames=None):
    scope = RequestScope(
        owner_id="local",
        acting_user_id="local",
        application_id=definition.application_id,
        workspace_id="synthetic-shelf" if parse_frames else None,
        request_id="synthetic-trace",
    )
    settings = SyntheticSettings(
        _env_file=None,
        ai_provider="fake",
        ai_model="fake-model",
        app_environment="test",
        inference_profile="offline_fake",
        inference_cost_mode="offline_fake",
    )
    context = ApplicationContextRequest(scope=scope, definition=definition)
    assembler = TraceAssembler(settings, FakeTokenCounter())
    receiver = Receiver(("Synthetic catalogue reply.",))
    conversations = InMemoryConversationRepository()
    messages = InMemoryMessageRepository(conversations)
    now = datetime.now(UTC)
    coordinates = {
        "owner_id": scope.owner_id,
        "application_id": scope.application_id,
        "workspace_id": scope.workspace_id,
        "scope_version": 2,
    }
    with request(scope):
        conversation = conversations.create(
            Conversation(
                id=uuid4(),
                title="Synthetic catalogue",
                created_at=now,
                updated_at=now,
                **coordinates,
            )
        )
        parent = None
        for role, content in (
            ("user", "Record a catalogue preference."),
            ("assistant", "Recorded."),
        ):
            message = messages.create(
                Message(
                    id=uuid4(),
                    conversation_id=conversation.id,
                    parent_message_id=parent,
                    role=role,
                    status="completed",
                    content=content,
                    created_at=now,
                    **coordinates,
                )
            )
            parent = message.id
        service = ChatTurnService(
            conversations,
            messages,
            receiver,
            owner_id=scope.owner_id,
            application_context=context,
            model=receiver.identity.model_id,
            context_assembler=assembler,
        )
        started = perf_counter()
        intent = ContinuationRequest(
            content="Review the catalogue preference.", idempotency_key=uuid4()
        )

        async def collect():
            return [
                frame.encode()
                async for frame in sse_frames(
                    service.continue_turn(conversation.id, intent)
                )
            ]

        frames = await collect()
        replay = await collect()
        if parse_frames:
            assert parse_frames(frames) == parse_frames(replay)
        else:
            assert any(b"response.completed" in frame for frame in frames)
            assert any(b"response.completed" in frame for frame in replay)
        assert len(receiver.requests) == 1
    manifest = assembler.observed
    sent = receiver.requests[0]
    permit = receiver.inference_contexts[0]
    assert permit is not None
    assert manifest.actual_input_tokens <= manifest.global_input_tokens
    assert not any(item.source_class == "ai_memory" for item in manifest.items)
    assert not any(item.source_class.startswith("domain_") for item in manifest.items)
    return {
        "application": definition.application_id,
        "transport": "in_process_sse_framing",
        "selected_messages": len(manifest.selected_message_ids),
        "eligible_messages": 3,
        "selected_source_items": len(manifest.injected_item_ids),
        "excluded_history": dict(
            Counter(reason for _, reason in manifest.excluded_messages)
        ),
        "excluded_source_items": dict(
            Counter(item.omission_reason for item in manifest.omitted_items)
        ),
        "input_units": manifest.actual_input_tokens,
        "input_unit_limit": manifest.global_input_tokens,
        "counter": manifest.counter_kind,
        "input_content_bytes": sum(len(m.content.encode()) for m in sent),
        "turn_and_replay_ms": round((perf_counter() - started) * 1000, 3),
        "permit": asdict(permit),
        "receiver_calls": len(receiver.requests),
        "recovered_original_key": True,
    }


def installed_logbook():
    import reading_logbook
    import reading_logbook_host
    from reading_logbook.client import read_completion

    for package in (reading_logbook, reading_logbook_host):
        assert "site-packages" in Path(package.__file__).resolve().parts
    with TemporaryDirectory(prefix="catalogue-membership-") as directory:
        membership = Path(directory) / "members.json"
        membership.write_text(
            '{"schema_version":"reading-logbook-membership-v1","memberships":[]}'
        )
        os.environ["READING_LOGBOOK_MEMBERSHIP_FILE"] = str(membership)
        definition = reading_logbook_host.application().definitions[0]
    return asyncio.run(run_trace(definition, read_completion))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed-logbook", action="store_true")
    parser.add_argument("--profile-receipt", type=Path)
    args = parser.parse_args()
    builtin = default_application_registry().registration("personal_ai").definition
    rows = [asyncio.run(run_trace(builtin))]
    if args.installed_logbook:
        rows.append(installed_logbook())
    profile = (
        json.loads(args.profile_receipt.read_bytes())
        if args.profile_receipt is not None
        else None
    )
    print(
        json.dumps(
            {
                "provenance": provenance(args.profile_receipt),
                "artifact_profile_receipt": profile,
                "traces": rows,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
