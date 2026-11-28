"""OpenAI 호출을 한곳에 모은 얇은 래퍼.

규칙
- 서비스 코드는 OpenAI SDK를 직접 쓰지 않고 반드시 이 모듈의 함수를 쓴다.
- 모델·최대 출력 토큰·타임아웃은 app.config 설정을 따른다.
- 시스템 프롬프트는 prompts/ 폴더의 파일을 이름으로 불러온다 (load_prompt).
- 호출마다 토큰 사용량을 로그로 남긴다 (팀 API 한도 관리용).
- API 키는 응답·로그·예외 메시지에 절대 노출하지 않는다.

사용 예
    from app.services.llm import generate
    text = generate("사용자 입력", prompt_name="summarize")
"""

import logging
import re
from functools import lru_cache
from pathlib import Path

from openai import OpenAI, OpenAIError

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"
PROMPT_SUFFIXES = (".md", ".txt")
# 파일 이름만 허용 (경로 이동 방지): 영문/숫자/_/-, 선택적으로 .md/.txt 확장자
_PROMPT_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*(\.md|\.txt)?$")


class LLMError(RuntimeError):
    """LLM 호출 실패. 메시지에 비밀값을 담지 않는다."""


def load_prompt(name: str) -> str:
    """prompts/ 폴더에서 이름으로 프롬프트를 읽는다.

    load_prompt("summarize") → prompts/summarize.md 또는 prompts/summarize.txt
    확장자를 붙여 load_prompt("summarize.txt")처럼 불러도 된다.
    """
    if not _PROMPT_NAME_RE.fullmatch(name) or Path(name).stem.upper() == "README":
        raise ValueError(f"잘못된 프롬프트 이름입니다: {name!r}")

    if name.endswith(PROMPT_SUFFIXES):
        candidates = [PROMPTS_DIR / name]
    else:
        candidates = [PROMPTS_DIR / f"{name}{suffix}" for suffix in PROMPT_SUFFIXES]

    for path in candidates:
        if path.is_file():
            return path.read_text(encoding="utf-8").strip()

    raise FileNotFoundError(f"프롬프트 파일을 찾을 수 없습니다: {name} (위치: prompts/)")


def _build_client(settings: Settings) -> OpenAI:
    if settings.openai_api_key is None:
        raise LLMError("OPENAI_API_KEY가 설정되지 않았습니다. .env 또는 환경변수를 확인하세요.")
    return OpenAI(
        api_key=settings.openai_api_key.get_secret_value(),
        timeout=settings.openai_timeout_seconds,
    )


@lru_cache
def get_client() -> OpenAI:
    """프로세스당 하나의 OpenAI 클라이언트를 재사용한다 (첫 호출 시 생성)."""
    return _build_client(get_settings())


def _log_usage(response, *, model: str, prompt_name: str | None) -> None:
    usage = getattr(response, "usage", None)
    if usage is None:
        logger.warning("llm_usage unavailable model=%s prompt=%s", model, prompt_name)
        return
    output_details = getattr(usage, "output_tokens_details", None)
    reasoning_tokens = getattr(output_details, "reasoning_tokens", None)
    logger.info(
        "llm_usage model=%s prompt=%s input_tokens=%s output_tokens=%s "
        "reasoning_tokens=%s total_tokens=%s response_id=%s",
        model,
        prompt_name,
        usage.input_tokens,
        usage.output_tokens,
        reasoning_tokens,
        usage.total_tokens,
        getattr(response, "id", None),
    )


def generate(
    user_input: str,
    *,
    prompt_name: str | None = None,
    system_prompt: str | None = None,
    max_output_tokens: int | None = None,
    client: OpenAI | None = None,
) -> str:
    """텍스트 입력을 보내고 모델의 텍스트 응답을 돌려준다.

    - prompt_name: prompts/ 폴더의 프롬프트 이름 (시스템 프롬프트로 사용)
    - system_prompt: 직접 넘기는 시스템 프롬프트 (prompt_name과 동시에 쓰지 않는다)
    - max_output_tokens: 설정값보다 작게 제한하고 싶을 때만 지정
    - client: 테스트에서 mock 클라이언트를 주입할 때 사용
    """
    if prompt_name and system_prompt:
        raise ValueError("prompt_name과 system_prompt 중 하나만 지정하세요.")

    settings = get_settings()
    instructions = load_prompt(prompt_name) if prompt_name else system_prompt
    client = client or get_client()
    model = settings.openai_model

    try:
        response = client.responses.create(
            model=model,
            instructions=instructions,
            input=user_input,
            max_output_tokens=max_output_tokens or settings.openai_max_output_tokens,
        )
    except OpenAIError as exc:
        # 예외 메시지에는 키 일부가 포함될 수 있으므로 종류만 기록한다.
        status = getattr(exc, "status_code", None)
        logger.error(
            "llm_error model=%s prompt=%s error=%s status=%s",
            model,
            prompt_name,
            type(exc).__name__,
            status,
        )
        raise LLMError(f"OpenAI 호출에 실패했습니다 ({type(exc).__name__}).") from None

    _log_usage(response, model=model, prompt_name=prompt_name)

    if getattr(response, "status", None) == "incomplete":
        logger.warning(
            "llm_incomplete model=%s prompt=%s reason=%s",
            model,
            prompt_name,
            getattr(getattr(response, "incomplete_details", None), "reason", None),
        )

    return response.output_text
