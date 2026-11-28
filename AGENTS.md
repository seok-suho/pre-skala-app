# AGENTS.md

Codex 등 Claude Code 외의 코딩 에이전트를 위한 안내입니다.

**이 저장소의 규칙은 [CLAUDE.md](CLAUDE.md)를 따릅니다.** 작업 전에 CLAUDE.md 전체를 읽으세요.
이 파일과 CLAUDE.md가 다르면 CLAUDE.md가 우선입니다.

## 핵심 규칙 요약

- 작업 전 `git switch main` → `git pull` → 새 브랜치(`feature/`, `fix/`, `docs/`)
- main에 직접 push 금지. 모든 변경은 PR, CI(pytest + docker build) 통과 필수
- Conventional Commits(`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`, `ci:`, `build:`), 첫 줄 50자 안팎, 커밋 하나에 목적 하나
- 요청받은 영역 밖의 파일은 수정하지 않음. 공용 파일(`requirements.txt`, `app/main.py`, `app/config.py`, `Dockerfile`, `.github/`)을 바꾸면 PR 설명에 명시
- 비밀값 하드코딩 금지, `.env` 커밋 금지
- OpenAI 호출은 `app/services/llm.py`를 통해서만. 프롬프트는 `prompts/` 파일로. 테스트·CI에서는 반드시 mock
- 재무 수치는 코드로 결정론적으로 계산. LLM에게 숫자를 계산·생성시키지 않음. 화면의 모든 수치에 계산 근거와 가정을 함께 제공
- `/health`는 외부 의존성 없이 유지, 포트 8000 유지
- 완료 전 `pytest -v` 통과 확인
