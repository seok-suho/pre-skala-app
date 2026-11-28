"""FastAPI 진입점.

기능 라우터는 app/routers/<이름>.py 에 APIRouter로 만들고,
create_app() 안에서 include_router로 붙인다.
"""

import logging

from fastapi import FastAPI

# uvicorn은 자기 로거만 설정하므로, app.* 로거(예: LLM 토큰 사용량)가 출력되도록 기본 핸들러를 둔다.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


def create_app() -> FastAPI:
    app = FastAPI(title="pre-skala-app")

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        # Kubernetes readiness/liveness probe용.
        # DB·OpenAI 등 외부 호출 없이 즉시 응답해야 한다. 여기에 의존성을 추가하지 말 것.
        return {"status": "ok"}

    # 기능 라우터 등록 예시:
    # from app.routers import example
    # app.include_router(example.router, prefix="/api/example", tags=["example"])

    return app


app = create_app()
