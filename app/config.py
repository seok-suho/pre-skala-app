"""애플리케이션 설정.

- 로컬: 프로젝트 루트의 .env 파일에서 읽는다 (.env.example을 복사해서 사용).
- 배포(EKS): 컨테이너 환경변수에서 읽는다. 환경변수가 .env보다 우선한다.
- 비밀값(OPENAI_API_KEY)은 절대 코드에 하드코딩하지 않는다.
"""

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        # .env.example을 그대로 복사해 값이 빈 칸(OPENAI_MODEL=)이어도 기본값을 쓰도록 한다.
        env_ignore_empty=True,
        extra="ignore",
    )

    app_env: str = "local"

    # SecretStr: repr/로그에 찍혀도 '**********'로 가려진다. 기본값 없음.
    openai_api_key: SecretStr | None = None
    # 저렴한 소형 모델을 기본으로 하고, 필요하면 환경변수 OPENAI_MODEL로 교체한다.
    openai_model: str = "gpt-5.4-mini"
    # 추론(reasoning) 모델은 추론 토큰도 이 한도에 포함된다.
    openai_max_output_tokens: int = Field(default=2048, gt=0)
    openai_timeout_seconds: float = Field(default=30.0, gt=0)


@lru_cache
def get_settings() -> Settings:
    """설정을 한 번만 읽어 재사용한다. 테스트에서는 get_settings.cache_clear()로 초기화."""
    return Settings()
