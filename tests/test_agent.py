import io
import json

import pytest

from upgrade_rehearsal.agent import DEFAULT_OPENAI_BASE_URL, analyze_failure, gpt_response, openai_responses_url
from upgrade_rehearsal.evidence import FAIL, INVALID_PATH_V137, CheckError, PathResult, Report, application_signal
from upgrade_rehearsal.spec import DIRECT, DOCS, STAGED, TARGET


def test_application_log_requires_the_exact_documented_error():
    line = "immich-1  | \x1b[31m[Nest] 7  - 01/01/2025, 00:00:00 ERROR [Api:DatabaseRepository] "
    assert application_signal(line + "Migrations failed: Error: Invalid upgrade path\x1b[0m", TARGET) == "invalid-upgrade-path"
    assert application_signal(line + INVALID_PATH_V137, TARGET) == "invalid-upgrade-path"
    assert application_signal("docker: Migrations failed: Error: Invalid upgrade path", TARGET) is None
    assert application_signal(line + "Migrations failed: password=secret /private/photograph.png", TARGET) == "migration-failed"
    assert application_signal(line + "Migrations failed: Error: Invalid upgrade path elsewhere", TARGET) == "migration-failed"


@pytest.mark.parametrize("result, expected", [("valid", "GPT"), ("unknown-path", "GPT fallback"),
                                              ("secret", "GPT fallback"), ("unavailable", "GPT fallback")])
def test_model_analysis_is_evidence_bound_and_cannot_expand_paths(result, expected):
    report = Report("run")
    path = PathResult("Path A", DIRECT)

    def fail():
        raise CheckError("invalid-upgrade-path", "Migrations failed: Error: Invalid upgrade path", FAIL)

    with pytest.raises(CheckError):
        report.step(path.stages, "migration", fail, version=TARGET)
    path.finish()

    def respond(prompt, payload):
        assert "untried" in prompt and payload["candidates"] == (STAGED,)
        assert payload["documents"]["typeorm"] == DOCS["typeorm"]
        assert "E001" in json.dumps(payload)
        if result == "unavailable":
            raise TimeoutError("super-secret")
        return {"failure_stage": "migration", "evidence_ids": ["E001"],
                "documentation_links": [DOCS["typeorm"]],
                "next_path": ["v1.142.0"] if result == "unknown-path" else list(STAGED),
                "diagnosis": "super-secret" if result == "secret" else "typeorm-upgrade-path"}

    item = analyze_failure(report, path, (STAGED, ("v1.142.0",)), respond)
    assert item["mode"] == expected
    assert item["next_path"] == (list(STAGED) if result == "valid" else None)
    assert "super-secret" not in json.dumps(item)


def test_openai_base_url_normalization_and_custom_endpoint(monkeypatch):
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    assert openai_responses_url() == f"{DEFAULT_OPENAI_BASE_URL}/responses"
    assert openai_responses_url("   ") == f"{DEFAULT_OPENAI_BASE_URL}/responses"
    assert openai_responses_url("https://gateway.example/openai/v1///") == "https://gateway.example/openai/v1/responses"
    assert openai_responses_url("https://gateway.example/openai/v1/responses") == "https://gateway.example/openai/v1/responses"
    assert openai_responses_url("https://gateway.example/openai/v1/responses/") == "https://gateway.example/openai/v1/responses"
    with pytest.raises(ValueError, match="http or https"):
        openai_responses_url("file:///etc/passwd")

    seen_urls = []
    structured = {
        "failure_stage": "migration",
        "evidence_ids": ["E001"],
        "documentation_links": [DOCS["typeorm"]],
        "next_path": list(STAGED),
        "diagnosis": "typeorm-upgrade-path",
    }

    def fake_urlopen(request, *, timeout):
        seen_urls.append(request.full_url)
        return io.StringIO(json.dumps({
            "output": [{"type": "message", "content": [{"type": "output_text", "text": json.dumps(structured)}]}],
        }))

    monkeypatch.setattr("upgrade_rehearsal.agent.urlopen", fake_urlopen)
    reply = gpt_response("test-key", "gpt-5.4-mini", "prompt", {"path": DIRECT}, base_url="https://gateway.example/v1/")
    assert reply == structured
    assert seen_urls == ["https://gateway.example/v1/responses"]
