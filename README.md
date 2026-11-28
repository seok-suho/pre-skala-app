# pre-skala-app

Pre-SKALA 해커톤 팀 서비스입니다.

## 서비스 소개

> TBD — 기능이 확정되면 여기에 서비스 설명, 주요 기능, 화면/엔드포인트를 정리합니다.

- 스택: Python 3.12 · FastAPI · OpenAI API
- 배포: GitHub → GitHub Actions → AWS ECR → AWS EKS

## 로컬 실행

Python 3.12가 필요합니다. 아래 명령은 모두 저장소 최상위 폴더에서 실행합니다.

### macOS

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # .env를 열어 OPENAI_API_KEY 입력
uvicorn app.main:app --reload
```

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1    # 실행 정책 오류 시: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements-dev.txt
Copy-Item .env.example .env   # .env를 열어 OPENAI_API_KEY 입력
uvicorn app.main:app --reload
```

실행 후 확인:

- http://127.0.0.1:8000/health → `{"status":"ok"}`
- http://127.0.0.1:8000/docs → API 문서(Swagger UI)

> `.env`는 절대 커밋하지 마세요 (`.gitignore`에 등록되어 있음). API 키는 채팅·PR·코드에 붙여넣지 않습니다.

## 테스트

```bash
pytest -v
```

테스트는 OpenAI 클라이언트를 mock 처리하므로 API 키 없이 실행되고, 비용이 발생하지 않습니다.

## Docker

```bash
# 빌드 (Apple Silicon Mac은 EKS 노드와 아키텍처를 맞추기 위해 --platform 지정)
docker build --platform linux/amd64 -t pre-skala-app:local .
# Intel Mac / Windows / Linux
docker build -t pre-skala-app:local .

# 실행
docker run --rm -p 8000:8000 --env-file .env pre-skala-app:local
# Apple Silicon에서 amd64 이미지를 실행할 때
docker run --rm --platform linux/amd64 -p 8000:8000 --env-file .env pre-skala-app:local
```

## 설정 (환경변수)

| 이름 | 기본값 | 설명 |
| --- | --- | --- |
| `APP_ENV` | `local` | 실행 환경 이름 |
| `OPENAI_API_KEY` | (없음) | OpenAI API 키. 로컬은 `.env`, 배포는 Kubernetes Secret으로 주입 |
| `OPENAI_MODEL` | `gpt-5.4-mini` | 사용할 모델 |
| `OPENAI_MAX_OUTPUT_TOKENS` | `2048` | 응답 최대 토큰 (추론 토큰 포함) |
| `OPENAI_TIMEOUT_SECONDS` | `30` | OpenAI 요청 타임아웃(초) |

LLM 호출마다 `llm_usage ... total_tokens=...` 로그가 남습니다. 팀 API 한도(250달러) 관리에 사용하세요.

## 협업 규칙 요약

자세한 규칙은 [CLAUDE.md](CLAUDE.md)에 있으며, 팀원 모두의 코딩 에이전트가 이 파일을 따릅니다. (Codex 등은 [AGENTS.md](AGENTS.md))

- 작업 전 `git switch main` → `git pull` → `feature/…`, `fix/…`, `docs/…` 브랜치 생성
- main 직접 push 금지, 모든 변경은 PR + CI 통과
- 커밋은 Conventional Commits (`feat:`, `fix:`, `docs:` …), 커밋 하나에 목적 하나
- OpenAI 호출은 `app/services/llm.py`로만, 프롬프트는 [`prompts/`](prompts/README.md) 폴더 파일로
- 재무 수치는 코드로 계산하고 LLM에게 계산시키지 않음, 모든 수치에 근거·가정 표시
- 비밀값 하드코딩·`.env` 커밋 금지
