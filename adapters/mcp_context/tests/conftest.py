import pytest
from personal_ai_mcp_context import server


@pytest.fixture
def publications(monkeypatch):
    published = []
    original = server._State.publish

    def observe(state, pending, citations):
        original(state, pending, citations)
        published.append((len(pending), len(citations)))

    monkeypatch.setattr(server._State, "publish", observe)
    return published
