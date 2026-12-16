"""Which provider gets called and how failures come back. A fake client, no network."""

from types import SimpleNamespace

import httpx2
import openai
import pytest

from extractor import config, llm
from extractor.schemas import CensusColumns


@pytest.fixture(autouse=True)
def no_keys(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.setattr(config, "LLM_MODEL", "")
    monkeypatch.setattr(llm, "sleep", lambda seconds: None)


class FakeCompletions:
    def __init__(self, answers):
        self.answers = list(answers)
        self.calls = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def _fake_client(monkeypatch, *answers):
    completions = FakeCompletions(answers)
    monkeypatch.setattr(llm, "_client", SimpleNamespace(chat=SimpleNamespace(completions=completions)))
    return completions


def _completion(parsed):
    message = SimpleNamespace(parsed=parsed, refusal=None)
    usage = SimpleNamespace(prompt_tokens=120, completion_tokens=30)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)


def _rate_limited():
    response = httpx2.Response(429, request=httpx2.Request("POST", "https://example.test"))
    return openai.RateLimitError("quota", response=response, body=None)


def test_a_gemini_key_sends_calls_to_googles_endpoint(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_API_KEY", "other-key")
    assert str(llm._get_client().base_url) == config.GEMINI_BASE_URL
    assert llm.model_name() == "gemini-3.5-flash-lite"


def test_an_openai_key_alone_uses_openai(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    assert str(llm._get_client().base_url).startswith("https://api.openai.com")
    assert llm.model_name() == "gpt-5.4-mini"


def test_llm_model_picks_another_model(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(config, "LLM_MODEL", "gemini-3.8-flash")
    assert llm.model_name() == "gemini-3.8-flash"


def test_without_a_key_live_runs_are_off():
    with pytest.raises(llm.LlmNotConfigured):
        llm._get_client()


def test_gemini_keeps_its_default_temperature(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    columns = CensusColumns(
        employee_id=None, employee_name=None, member_name="D", relationship=None,
        date_of_birth=None, gender=None, sum_insured=None,
    )
    completions = _fake_client(monkeypatch, _completion(columns))
    parsed, usage = llm.parse([{"role": "user", "content": "map it"}], CensusColumns)
    assert parsed is columns
    assert usage == {"input_tokens": 120, "output_tokens": 30}
    assert "temperature" not in completions.calls[0]
    assert completions.calls[0]["model"] == "gemini-3.5-flash-lite"


def test_openai_runs_at_temperature_0(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    completions = _fake_client(monkeypatch, _completion("answer"))
    llm.parse([], CensusColumns)
    assert completions.calls[0]["temperature"] == 0


def test_one_rate_limit_is_retried(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    completions = _fake_client(monkeypatch, _rate_limited(), _completion("answer"))
    assert llm.parse([], CensusColumns)[0] == "answer"
    assert len(completions.calls) == 2


def test_still_rate_limited_after_the_retries_means_the_quota_is_used_up(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    completions = _fake_client(monkeypatch, *[_rate_limited()] * (config.MAX_RETRIES + 1))
    with pytest.raises(llm.LlmBusy):
        llm.parse([], CensusColumns)
    assert len(completions.calls) == config.MAX_RETRIES + 1


def test_an_answer_that_does_not_fit_the_schema_fails(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    _fake_client(monkeypatch, _completion(None))
    with pytest.raises(llm.LlmFailed) as caught:
        llm.parse([], CensusColumns)
    assert not isinstance(caught.value, llm.LlmBusy)
