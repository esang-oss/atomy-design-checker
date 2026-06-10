# atomy-design-checker — 프로젝트 계획서

## 목표
해외·타 업체가 제출한 애터미 제품 패키지 디자인 이미지를 애터미 공식 디자인 가이드와 비교하여, 준수 점수(0~100)와 항목별 피드백을 자동으로 제공한다.

## 아키텍처
```
이미지 업로드 (Next.js UI)
  → POST /api/score (FastAPI)
  → services/scorer.py (Claude Vision API 호출)
  → 점수 + 피드백 생성
  → 결과 반환 (JSON)
  → 결과 화면 표시 (Next.js)
```

## 기술 스택
- 백엔드: Python 3.13 + FastAPI → Railway 배포
- 프론트엔드: TypeScript + Next.js 15 → Vercel 배포
- AI 엔진: Claude Vision API (Anthropic)
- 테스트: pytest (backend), vitest (frontend)
- 린트: ruff (backend), eslint (frontend)

## DDD 매핑
| 파일/모듈 | 도메인 | 역할 |
|-----------|--------|------|
| `backend/src/api/score.py` | api | 이미지 수신, 채점 요청, 결과 반환 |
| `backend/src/services/scorer.py` | services | Claude Vision 호출, 점수 산출 |
| `backend/src/services/guide_loader.py` | services | 디자인 가이드 로딩 및 파싱 |
| `backend/src/db/history.py` | db | 채점 이력 저장/조회 |
| `frontend/app/page.tsx` | frontend | 이미지 업로드 UI |
| `frontend/app/result/page.tsx` | frontend | 채점 결과 표시 |

## Phase별 구현 계획

### Phase 1: 기반 구축
- [ ] 백엔드 FastAPI 기본 라우터 세팅 (`/health`, `/api/score`)
- [ ] 프론트엔드 이미지 업로드 폼 구현
- [ ] Claude Vision API 연동 테스트 (단일 이미지 분석)
- [ ] 디자인 가이드 데이터 구조 정의 (JSON 또는 텍스트)

### Phase 2: 핵심 기능
- [ ] 채점 로직 구현 (가이드 항목별 점수 + 총점)
- [ ] 항목별 피드백 한국어 생성
- [ ] 결과 표시 페이지 구현
- [ ] REST API 문서화 (Swagger UI 자동 생성)
- [ ] 채점 이력 저장 (선택)

### Phase 3: 배포 & 검증
- [ ] Railway 백엔드 배포 설정
- [ ] Vercel 프론트엔드 배포 설정
- [ ] 실제 디자인 이미지 5종 이상으로 정확도 검증
- [ ] 외부 사용자 피드백 반영

## 채점 항목 (초안 — 디자인 가이드 수령 후 확정)
1. 애터미 로고 위치 및 크기
2. 브랜드 컬러 준수 (지정 색상 코드)
3. 폰트 종류 및 크기
4. 제품명 표기 규칙
5. 성분/정보 표기 위치
6. 전체 레이아웃 밸런스

## 메모리 정책 (ASMR)
- 주요 도메인: api / services / frontend
- decisions: Claude Vision 프롬프트 설계 결정, 채점 항목 확정 과정
- architecture: 가이드 데이터 저장 방식 결정
- learnings: Claude Vision API rate limit, 이미지 크기 제약
