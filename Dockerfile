FROM python:3.12-slim

# 로그가 버퍼링 없이 바로 출력되도록 (kubectl logs에서 토큰 사용량 확인용)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 의존성 레이어를 먼저 만들어, 코드만 바뀌면 pip install 단계를 캐시로 재사용한다.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY prompts ./prompts

# root가 아닌 사용자로 실행 (Kubernetes runAsNonRoot 정책 대응)
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser
USER 10001

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
