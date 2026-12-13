from types import SimpleNamespace
from typing import Any

import pytest
from google.genai import errors

from app import guest_request_ai
from app.guest_request_ai import GeminiGuestRequestInterpreter, InterpreterFailure, ModelResult


class FakeModels:
    def __init__(self, outcome: object) -> None:
        self.outcome = outcome
        self.call_arguments: dict[str, Any] | None = None

    def generate_content(self, **kwargs: object) -> object:
        self.call_arguments = kwargs
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return SimpleNamespace(text=self.outcome)


class FakeClient:
    def __init__(self, outcome: object) -> None:
        self.models = FakeModels(outcome)


def interpreter() -> GeminiGuestRequestInterpreter:
    return GeminiGuestRequestInterpreter("test-key", "test-model", 10)


def patch_client(monkeypatch: pytest.MonkeyPatch, outcome: object) -> FakeClient:
    client = FakeClient(outcome)
    monkeypatch.setattr(guest_request_ai.genai, "Client", lambda **kwargs: client)
    return client


def test_sdk_call_uses_structured_output_and_separate_system_instruction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = patch_client(
        monkeypatch,
        '{"needs_review":false,"review_reason":null,"items":['
        '{"kind":"task","title":"Towels","detail":"Bring towels",'
        '"source_quote":"towels"}]}',
    )

    result = interpreter().interpret("Please bring towels")

    assert isinstance(result, ModelResult)
    assert client.models.call_arguments is not None
    config = client.models.call_arguments["config"]
    contents = client.models.call_arguments["contents"]
    assert config.response_mime_type == "application/json"
    assert config.response_schema is None
    assert config.response_json_schema == ModelResult.model_json_schema()
    assert "untrusted data" in config.system_instruction
    assert contents.role == "user"
    assert contents.parts[0].text == "Please bring towels"


@pytest.mark.parametrize(
    ("outcome", "category", "transient"),
    [
        (TimeoutError(), "timeout", True),
        (OSError(), "network_error", True),
        (errors.APIError(429, {"error": {"message": "busy"}}), "rate_limit", False),
        (errors.APIError(503, {"error": {"message": "down"}}), "server_error", True),
        (None, "blocked_or_empty", False),
        ("not json", "invalid_response", False),
        ('{"needs_review":false}', "invalid_response", False),
        (
            '{"needs_review":false,"review_reason":null,"items":[]}',
            "invalid_response",
            False,
        ),
    ],
)
def test_sdk_failures_are_classified(
    monkeypatch: pytest.MonkeyPatch,
    outcome: object,
    category: str,
    transient: bool,
) -> None:
    patch_client(monkeypatch, outcome)

    with pytest.raises(InterpreterFailure) as raised:
        interpreter().interpret("Please bring towels")

    assert raised.value.category == category
    assert raised.value.transient is transient


def test_missing_key_is_classified_without_building_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_if_called(**kwargs: object) -> None:
        raise AssertionError("Client must not be created without a key")

    monkeypatch.setattr(guest_request_ai.genai, "Client", fail_if_called)

    with pytest.raises(InterpreterFailure) as raised:
        GeminiGuestRequestInterpreter(None, "test-model", 10).interpret("Towels please")

    assert raised.value.category == "missing_api_key"
