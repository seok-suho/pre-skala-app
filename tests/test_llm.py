"""app/services/llm.py 테스트.

실제 OpenAI API는 절대 호출하지 않는다:
- autouse fixture가 llm 모듈의 OpenAI 클래스를 MagicMock으로 바꿔치기한다.
- 가짜 API 키와 모델명을 환경변수로 넣어 로컬 .env 값의 영향을 받지 않게 한다.
"""

import logging
from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx
import openai
import pytest

from app.config import get_settings
from app.services import llm

FAKE_KEY = "sk-test-not-a-real-key-1234567890"


@pytest.fixture(autouse=True)
def isolated_llm(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_API_KEY", FAKE_KEY)
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    monkeypatch.setenv("OPENAI_MAX_OUTPUT_TOKENS", "321")
    monkeypatch.setenv("OPENAI_TIMEOUT_SECONDS", "7")
    fake_openai_cls = MagicMock(name="OpenAI")
    monkeypatch.setattr(llm, "OpenAI", fake_openai_cls)
    monkeypatch.setattr(llm, "PROMPTS_DIR", tmp_path)
    get_settings.cache_clear()
    llm.get_client.cache_clear()
    yield fake_openai_cls
    get_settings.cache_clear()
    llm.get_client.cache_clear()


def make_response(text="hello", *, status="completed"):
    return SimpleNamespace(
        id="resp_123",
        status=status,
        incomplete_details=None,
        output_text=text,
        usage=SimpleNamespace(
            input_tokens=10,
            output_tokens=5,
            output_tokens_details=SimpleNamespace(reasoning_tokens=2),
            total_tokens=15,
        ),
    )


def make_client(response=None):
    client = MagicMock()
    client.responses.create.return_value = response or make_response()
    return client


# --- load_prompt -----------------------------------------------------------


def test_load_prompt_reads_md_by_name(tmp_path):
    (tmp_path / "summarize.md").write_text("  요약해줘\n", encoding="utf-8")

    assert llm.load_prompt("summarize") == "요약해줘"


def test_load_prompt_reads_txt_and_explicit_suffix(tmp_path):
    (tmp_path / "classify.txt").write_text("분류해줘", encoding="utf-8")

    assert llm.load_prompt("classify") == "분류해줘"
    assert llm.load_prompt("classify.txt") == "분류해줘"


def test_load_prompt_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        llm.load_prompt("does-not-exist")


@pytest.mark.parametrize("name", ["../secret", "a/b", "..", "", ".env", "README", "x.py"])
def test_load_prompt_rejects_invalid_names(name):
    with pytest.raises(ValueError):
        llm.load_prompt(name)


# --- client ----------------------------------------------------------------


def test_get_client_uses_settings(isolated_llm):
    llm.get_client()

    isolated_llm.assert_called_once_with(api_key=FAKE_KEY, timeout=7.0)


def test_get_client_without_api_key_raises(monkeypatch):
    # 로컬 .env에 실제 키가 있어도 영향받지 않도록 캐시된 설정 객체의 값을 직접 비운다.
    monkeypatch.setattr(get_settings(), "openai_api_key", None)

    with pytest.raises(llm.LLMError):
        llm.get_client()


# --- generate --------------------------------------------------------------


def test_generate_uses_config_and_prompt_file(tmp_path):
    (tmp_path / "explain.md").write_text("결과를 설명해줘", encoding="utf-8")
    client = make_client(make_response("설명 결과"))

    result = llm.generate("입력값", prompt_name="explain", client=client)

    assert result == "설명 결과"
    client.responses.create.assert_called_once_with(
        model="test-model",
        instructions="결과를 설명해줘",
        input="입력값",
        max_output_tokens=321,
    )


def test_generate_uses_shared_client_by_default(isolated_llm):
    isolated_llm.return_value.responses.create.return_value = make_response("ok")

    assert llm.generate("hi") == "ok"
    isolated_llm.return_value.responses.create.assert_called_once()


def test_generate_max_output_tokens_override():
    client = make_client()

    llm.generate("hi", system_prompt="sys", max_output_tokens=50, client=client)

    kwargs = client.responses.create.call_args.kwargs
    assert kwargs["instructions"] == "sys"
    assert kwargs["max_output_tokens"] == 50


def test_generate_rejects_both_prompt_options():
    with pytest.raises(ValueError):
        llm.generate("hi", prompt_name="a", system_prompt="b", client=make_client())


def test_generate_logs_usage_without_api_key(caplog):
    caplog.set_level(logging.INFO, logger="app.services.llm")

    llm.generate("hi", client=make_client())

    assert "input_tokens=10" in caplog.text
    assert "output_tokens=5" in caplog.text
    assert "total_tokens=15" in caplog.text
    assert "model=test-model" in caplog.text
    assert FAKE_KEY not in caplog.text


def test_generate_warns_when_incomplete(caplog):
    caplog.set_level(logging.INFO, logger="app.services.llm")

    llm.generate("hi", client=make_client(make_response(status="incomplete")))

    assert "llm_incomplete" in caplog.text


def test_generate_wraps_openai_error_without_leaking_key(caplog):
    request = httpx.Request("POST", "https://api.openai.com/v1/responses")
    error = openai.AuthenticationError(
        f"Incorrect API key provided: {FAKE_KEY}",
        response=httpx.Response(401, request=request),
        body=None,
    )
    client = make_client()
    client.responses.create.side_effect = error

    with pytest.raises(llm.LLMError) as exc_info:
        llm.generate("hi", client=client)

    assert FAKE_KEY not in str(exc_info.value)
    assert exc_info.value.__cause__ is None
    assert FAKE_KEY not in caplog.text
    assert "AuthenticationError" in caplog.text
