import json
from pathlib import Path

import pytest

from imitatio.api.base import ProviderError, VisionRequest
from imitatio.api.openai_responses import (
    OpenAIResponsesProvider,
    parse_openai_response,
    resolve_api_key,
)
from imitatio.core.pricing import PricingError, get_model_pricing

ROOT = Path(__file__).resolve().parents[2]

REQUEST = VisionRequest(
    model="gpt-5.6-terra",
    system_prompt="Instrucciones de prueba",
    user_text="Transcribe.",
    image_bytes=b"fake-png-bytes",
    image_mime_type="image/png",
    image_sha256="a" * 64,
    response_schema={"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    detail="original",
    max_output_tokens=123,
    reasoning_effort="low",
    store=False,
)


def _completed_body(
    *,
    output_text='{"text": "x"}',
    input_tokens=100,
    output_tokens=20,
    cached_tokens=10,
    model="gpt-5.6-terra-2026-01-01",
):
    return {
        "id": "resp_123",
        "status": "completed",
        "model": model,
        "usage": {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "input_tokens_details": {"cached_tokens": cached_tokens},
        },
        "output": [
            {"type": "reasoning", "summary": [], "encrypted_content": "NO-GUARDAR"},
            {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "output_text", "text": output_text}],
            },
        ],
    }


def test_openai_provider_builds_strict_structured_request_and_parses_usage():
    captured = {}

    def transport(url, headers, body, timeout):
        captured["url"] = url
        captured["headers"] = headers
        captured["payload"] = json.loads(body.decode("utf-8"))
        captured["timeout"] = timeout
        return 200, json.dumps(_completed_body()).encode("utf-8")

    provider = OpenAIResponsesProvider(
        "sk-test-secret", transport=transport, sleep=lambda _: None
    )
    assert "sk-test-secret" not in repr(provider)
    response = provider.transcribe_vision(REQUEST)
    assert response.status == "completed"
    assert response.output_text == '{"text": "x"}'
    assert response.input_tokens == 100
    assert response.output_tokens == 20
    assert response.cached_tokens == 10
    assert response.response_model == "gpt-5.6-terra-2026-01-01"
    assert response.attempts == 1
    payload = captured["payload"]
    assert payload["model"] == "gpt-5.6-terra"
    assert payload["max_output_tokens"] == 123
    assert payload["reasoning"] == {"effort": "low"}
    assert payload["store"] is False
    assert payload["text"]["format"]["type"] == "json_schema"
    assert payload["text"]["format"]["strict"] is True
    image_part = payload["input"][1]["content"][1]
    assert image_part["type"] == "input_image"
    assert image_part["detail"] == "original"
    assert image_part["image_url"].startswith("data:image/png;base64,")
    assert captured["headers"]["Authorization"] == "Bearer sk-test-secret"

    # La salida cruda filtrada nunca guarda razonamiento privado.
    assert "NO-GUARDAR" not in json.dumps(response.raw)
    assert all(item["type"] == "message" for item in response.raw["output"])


def _sse_body(events: list[dict]) -> list[bytes]:
    lines: list[bytes] = []
    for event in events:
        lines.append(f"data: {json.dumps(event, ensure_ascii=False)}\n".encode("utf-8"))
        lines.append(b"\n")
    return lines


def test_openai_provider_streams_sse_and_reconstructs_text_if_needed():
    captured = {}

    def stream_transport(url, headers, body, timeout):
        captured["url"] = url
        captured["headers"] = headers
        captured["payload"] = json.loads(body.decode("utf-8"))
        completed = _completed_body()
        completed.pop("output")
        lines = _sse_body(
            [
                {"type": "response.created", "response": {"id": "resp_123"}},
                {
                    "type": "response.output_text.delta",
                    "delta": '{"text": ',
                },
                {
                    "type": "response.output_text.delta",
                    "delta": '"x"}',
                },
                {"type": "response.completed", "response": completed},
            ]
        )
        return 200, iter(lines)

    provider = OpenAIResponsesProvider(
        "sk-test-secret",
        stream_transport=stream_transport,
        sleep=lambda _: None,
        stream=True,
    )
    response = provider.transcribe_vision(REQUEST)
    assert response.status == "completed"
    assert response.output_text == '{"text": "x"}'
    assert response.input_tokens == 100
    assert response.output_tokens == 20
    assert captured["headers"]["Accept"] == "text/event-stream"
    assert captured["payload"]["stream"] is True


def test_openai_provider_stream_interruption_is_retried():
    calls = []
    sleeps = []

    def stream_transport(url, headers, body, timeout):
        calls.append(1)
        if len(calls) == 1:
            return 200, iter([b"data: {\"type\": \"response.created\"}\n", b"\n"])
        lines = _sse_body([{"type": "response.completed", "response": _completed_body()}])
        return 200, iter(lines)

    provider = OpenAIResponsesProvider(
        "sk-test",
        stream_transport=stream_transport,
        sleep=sleeps.append,
        max_retries=2,
        backoff_base=2.0,
        stream=True,
    )
    response = provider.transcribe_vision(REQUEST)
    assert response.status == "completed"
    assert response.attempts == 2
    assert len(calls) == 2
    assert sleeps == [2.0]


def test_openai_provider_text_only_request_omits_input_image():
    captured = {}

    def transport(url, headers, body, timeout):
        captured["payload"] = json.loads(body.decode("utf-8"))
        return 200, json.dumps(_completed_body()).encode("utf-8")

    request = VisionRequest(
        model=REQUEST.model,
        system_prompt=REQUEST.system_prompt,
        user_text=REQUEST.user_text,
        image_bytes=b"",
        image_mime_type=REQUEST.image_mime_type,
        image_sha256=REQUEST.image_sha256,
        response_schema=REQUEST.response_schema,
        detail=REQUEST.detail,
        max_output_tokens=REQUEST.max_output_tokens,
        reasoning_effort=REQUEST.reasoning_effort,
        store=False,
        include_image=False,
    )
    provider = OpenAIResponsesProvider(
        "sk-test-secret", transport=transport, sleep=lambda _: None
    )
    provider.transcribe_vision(request)
    content = captured["payload"]["input"][1]["content"]
    assert len(content) == 1
    assert content[0]["type"] == "input_text"
    assert all(part.get("type") != "input_image" for part in content)


def test_openai_provider_retries_retryable_errors_and_stops():
    statuses = [429, 503, 200]
    sleeps = []

    def transport(url, headers, body, timeout):
        status = statuses.pop(0)
        if status == 200:
            return 200, json.dumps(_completed_body()).encode("utf-8")
        return status, json.dumps({"error": {"message": "rate limit"}}).encode("utf-8")

    provider = OpenAIResponsesProvider(
        "sk-test", transport=transport, sleep=sleeps.append, max_retries=3, backoff_base=2.0
    )
    response = provider.transcribe_vision(REQUEST)
    assert response.attempts == 3
    assert sleeps == [2.0, 4.0]


def test_openai_provider_does_not_retry_non_retryable_error():
    calls = []
    sleeps = []

    def transport(url, headers, body, timeout):
        calls.append(1)
        return 400, json.dumps({"error": {"message": "bad schema"}}).encode("utf-8")

    provider = OpenAIResponsesProvider(
        "sk-test", transport=transport, sleep=sleeps.append, max_retries=3
    )
    with pytest.raises(ProviderError, match="HTTP 400: bad schema") as excinfo:
        provider.transcribe_vision(REQUEST)
    assert excinfo.value.attempts == 1
    assert excinfo.value.status_code == 400
    assert len(calls) == 1
    assert sleeps == []


def test_parse_incomplete_and_refusal_keep_usage_without_private_reasoning():
    body = _completed_body()
    body["status"] = "incomplete"
    body["incomplete_details"] = {"reason": "max_output_tokens"}
    parsed = parse_openai_response(body, REQUEST, attempts=1, elapsed_ms=10)
    assert parsed.status == "incomplete"
    assert "max_output_tokens" in parsed.error
    assert parsed.total_tokens == 120
    assert "NO-GUARDAR" not in json.dumps(parsed.raw)

    refusal = {
        "id": "resp_ref",
        "status": "completed",
        "model": "gpt-5.6-terra",
        "usage": {"input_tokens": 5, "output_tokens": 1},
        "output": [
            {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "refusal", "refusal": "no puedo"}],
            }
        ],
    }
    parsed_ref = parse_openai_response(refusal, REQUEST, attempts=1, elapsed_ms=1)
    assert parsed_ref.status == "refusal"
    assert parsed_ref.error == "no puedo"
    assert parsed_ref.output_text is None


def test_resolve_api_key_reads_env_file_without_overriding_environment(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert resolve_api_key(tmp_path) is None
    (tmp_path / ".env").write_text(
        "# comentario\nOPENAI_API_KEY=\"sk-from-file\"\nOTRA=1\n", encoding="utf-8"
    )
    assert resolve_api_key(tmp_path) == "sk-from-file"
    monkeypatch.setenv("OPENAI_API_KEY", "sk-from-env")
    assert resolve_api_key(tmp_path) == "sk-from-env"


def test_real_pricing_config_is_active_with_registered_short_context_rates():
    pricing = get_model_pricing(ROOT, "openai", "gpt-5.6-terra")
    assert pricing.status == "active"
    assert pricing.currency == "USD"
    assert pricing.input_per_million == 2.0
    assert pricing.cached_input_per_million == 0.2
    assert pricing.output_per_million == 12.0
    assert pricing.effective_date == "2026-12-28"
    assert pricing.source_url == "https://platform.openai.com/docs/pricing"
