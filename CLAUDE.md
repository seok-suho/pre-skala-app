# CLAUDE.md — 팀 공용 에이전트 규칙

이 파일은 팀원 모두의 코딩 에이전트(Claude Code 등)가 작업 전에 읽는 공용 규칙입니다.
규칙을 바꾸려면 이 파일도 PR로 수정합니다.

## 프로젝트 개요

- Pre-SKALA 해커톤 서비스. OpenAI API를 사용하는 AI 서비스이며, 기능은 아직 정해지지 않았습니다 (TBD).
- 스택: Python 3.12, FastAPI, pydantic-settings, OpenAI Python SDK
- 배포 경로: GitHub → GitHub Actions → AWS ECR → AWS EKS (팀별 도메인)
- OpenAI API 한도는 **팀 전체 250달러**입니다. 불필요한 호출, 큰 모델, 긴 출력을 피합니다.

## 폴더 구조

```
.github/workflows/ci.yml       PR·main push마다 pytest → docker build
.github/pull_request_template.md
app/main.py                    FastAPI 앱 생성, /health, 라우터 등록 (공용)
app/config.py                  환경변수/.env 설정 (공용)
app/routers/                   기능별 API 라우터 (필요할 때 생성)
app/services/llm.py            OpenAI 호출 단일 창구
prompts/                       시스템 프롬프트 파일 (.md/.txt), 이름으로 불러옴
tests/                         pytest 테스트
requirements.txt               운영 의존성 (공용, 버전 고정)
requirements-dev.txt           개발·테스트 의존성
Dockerfile, .dockerignore      컨테이너 이미지 (공용)
```

- 새 기능은 `app/routers/<기능>.py`에 `APIRouter`로 만들고 `app/main.py`의 `create_app()`에서 `include_router`로 붙입니다.
- 비즈니스 로직(계산 등)은 `app/services/<기능>.py`에 두고, 라우터는 입출력만 다룹니다.
- 새 코드에는 `tests/test_<기능>.py` 테스트를 함께 추가합니다.

## Git 작업 순서

1. 작업 시작 전 항상:
   ```bash
   git switch main
   git pull
   git switch -c feature/<짧은-설명>   # 또는 fix/..., docs/...
   ```
2. 브랜치 접두어: `feature/` 새 기능, `fix/` 버그 수정, `docs/` 문서·프롬프트
3. **main에 직접 push 금지.** 모든 변경은 PR로 올리고 CI가 통과해야 합니다.
4. PR 템플릿(변경 내용 / 확인 방법 / Closes #)을 채웁니다.

## 커밋 규칙

- Conventional Commits: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`, `ci:`, `build:`
- 첫 줄은 50자 안팎, 무엇을 했는지 명확하게 (예: `feat: add budget input router`)
- 커밋 하나에 목적 하나. 기능 추가와 리팩터링을 섞지 않습니다.

## 작업 범위

- **요청받은 담당 영역 밖의 파일은 수정하지 않습니다.**
- 공용 파일(`requirements.txt`, `app/main.py`, `app/config.py`, `Dockerfile`, `.github/`)을 바꿔야 하면 최소한으로 바꾸고, **PR 설명에 무엇을 왜 바꿨는지 명시**합니다.
- 의존성을 추가할 때는 `requirements.txt`에 `==`로 버전을 고정합니다.

## 비밀값

- API 키·비밀번호 등 비밀값을 코드, 프롬프트, 테스트, 문서에 하드코딩하지 않습니다.
- `.env`는 절대 커밋하지 않습니다. 새 설정을 추가하면 `app/config.py`와 `.env.example`(빈 값)을 함께 수정합니다.
- 비밀값을 로그·API 응답·예외 메시지에 출력하지 않습니다.

## OpenAI 사용

- OpenAI 호출은 **반드시 `app/services/llm.py`를 통해서만** 합니다. 다른 곳에서 `openai` SDK를 직접 import하지 않습니다.
- 호출은 서버에서만 합니다. 브라우저/클라이언트에 키를 넘기지 않습니다.
- 시스템 프롬프트는 코드에 문자열로 박지 말고 `prompts/`에 파일로 두고 `generate(..., prompt_name="이름")`으로 불러옵니다.
- 모델은 기본값(소형 모델)을 사용합니다. 바꿔야 하면 코드가 아니라 `OPENAI_MODEL` 환경변수로 바꾸고 팀에 공유합니다.
- **테스트와 CI에서는 실제 API를 절대 호출하지 않습니다.** OpenAI 클라이언트를 mock 처리합니다 (`tests/test_llm.py` 참고). 실제 키가 필요한 테스트를 만들지 않습니다.

## 재무 수치 원칙

- 재무 수치(금액, 이율, 비율, 합계 등)는 **반드시 코드로 결정론적으로 계산**합니다.
- **LLM에게 숫자를 계산하거나 생성시키지 않습니다.** LLM은 입력 해석, 가정 정리, 결과 설명에만 사용합니다.
  - 좋은 흐름: 사용자 입력 → (LLM) 구조화된 값으로 해석 → (코드) 검증·계산 → (LLM) 계산된 결과를 설명
  - LLM이 해석한 값은 코드에서 타입·범위를 검증한 뒤 사용합니다.
- 화면에 보이는 **모든 수치에는 계산 근거(식)와 사용한 가정을 함께 제공**합니다. API 응답에도 값과 함께 근거·가정 필드를 둡니다.
- 계산 로직에는 반드시 단위 테스트를 붙입니다.

## 운영 제약

- `/health`는 DB·OpenAI 등 외부 의존성 없이 즉시 `{"status": "ok"}`를 반환하도록 유지합니다 (Kubernetes probe 용도).
- 서버 포트는 **8000**을 유지합니다 (Dockerfile, 배포 설정과 연결됨).

## 작업 완료 전 확인

```bash
pytest -v
```

테스트가 통과하지 않으면 PR을 올리지 않습니다.
