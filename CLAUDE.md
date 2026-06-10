---
user_level: intermediate
compliance: required
---

# atomy-design-checker — 애터미 패키지 디자인 가이드 준수도 자동 채점 서비스

## 목표
해외 또는 타 업체가 제출한 애터미 제품 패키지 디자인 이미지를 애터미 공식 디자인 가이드와 비교하여, 준수 점수와 상세 피드백을 자동으로 제공한다. 외부 공개 웹 서비스 + REST API 양쪽을 지원한다.

## 대화 스타일
- 전문 용어를 쓰되, 처음 나올 때 괄호로 쉬운 설명을 병기하세요
- 결정이 필요할 때는 선택지 + 장단점을 제시하세요
- 역제안을 먼저 하되, 기술적 이유를 간단히 덧붙이세요

## 기술 스택
- 언어: Python 3.13 (백엔드), TypeScript (프론트엔드)
- 패키지 관리: pip (backend), npm (frontend)
- 백엔드 프레임워크: FastAPI
- 프론트엔드 프레임워크: Next.js
- AI: Claude Vision API (Anthropic claude-opus-4-8 또는 claude-sonnet-4-6)
- 테스트: pytest (backend), vitest (frontend)
- 린트: ruff (backend), eslint (frontend)
- 배포: Railway (backend), Vercel (frontend)

## 핵심 명령어
- 백엔드 실행: `cd backend && uvicorn src.main:app --reload`
- 프론트엔드 실행: `cd frontend && npm run dev`
- 백엔드 테스트: `cd backend && pytest`
- 프론트엔드 테스트: `cd frontend && npm test`
- 백엔드 린트: `cd backend && ruff check .`
- 프론트엔드 린트: `cd frontend && npm run lint`

## 모노레포 구조
```
atomy-design-checker/
├── backend/                # FastAPI 서버
│   ├── src/
│   │   ├── config/         # 상수, 환경변수 검증
│   │   ├── api/            # 라우터 (엔드포인트)
│   │   ├── services/       # 비즈니스 로직 (채점, 가이드 비교)
│   │   └── db/             # 데이터 저장 (채점 이력)
│   └── tests/
├── frontend/               # Next.js 웹 화면
│   └── app/                # 페이지 (이미지 업로드, 결과 표시)
├── scripts/                # 배포/유틸 스크립트
└── docs/                   # 계획서, 컨텍스트, 체크리스트
```

## DDD 도메인 매핑
- `backend/src/api/` — HTTP 요청/응답 처리 (이미지 제출, 결과 조회)
- `backend/src/services/` — 채점 핵심 로직 (Claude Vision 호출, 점수 산출)
- `backend/src/db/` — 채점 이력 저장/조회

## API 키 목록 (.env)
- `ANTHROPIC_API_KEY`: Claude Vision API 호출용
- `COMPLIANCE_API_URL`: 컴플라이언스 서비스 URL
- `COMPLIANCE_API_KEY`: 컴플라이언스 서비스 인증키

## 코드 원칙
1. 항상 한글로 주석을 작성한다
2. 에러 처리는 반드시 try-except(try-catch)로 감싼다
3. 데이터가 없으면(Null/None) 추측하지 말고 "데이터 없음"으로 표기한다
4. 환경변수(.env)에 API 키를 저장하고, 절대 코드에 하드코딩하지 않는다
5. 함수명은 동사+명사 형태로 짓는다 (예: score_design_image, fetch_guide_rules)
6. 하나의 세션 = 하나의 도메인

## 작업 전 필수
1. docs/plan.md → docs/checklist.md → docs/context.md 순서로 읽기
2. /rpi [작업내용] 으로 시작
3. 작업 완료 후 위 문서들을 업데이트한다

## 컴플라이언스
이 프로젝트는 **조직 업무 프로젝트**입니다 (`compliance: required`).
- **규칙 소스**: Compliance Service API (`COMPLIANCE_API_URL` 환경변수)
- `/handoff` 시 `compliance-reviewer` 에이전트가 API 모드로 자동 감사를 수행합니다.
- **Fallback**: API 미연결 시 `~/.claude/compliance/policy.md` 사용
- **감사 로그**: `.claude/memory/compliance-audit/SESSION-{N}.md`

## 메모리 시스템 (ASMR v3.0 — 3-Tier)
- **Hot** (`docs/context.md`): 최근 3세션 압축 요약, 매 세션 자동 로드
- **Warm** (`.claude/memory/`): 활성 메모리 50개 이하, `/rpi`가 최대 5개 선택 조회
- **Cold** (`.claude/memory/archive/`): 종료된 Phase, superseded, 10세션 미참조 메모리
- `/handoff` 시 자동 Update/Extend/Derive + 강등/승격/배치 병합 수행
- 메모리 카테고리: decisions / architecture / bugs / learnings
