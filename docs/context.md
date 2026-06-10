# Context — atomy-design-checker
> Hot Tier: 최근 3세션 압축 요약 (자동 로드)
> 최종 업데이트: 2026-06-02 (세션 1 — Phase 1 핵심 구현 완료)

## 현재 Phase
Phase 1: 기반 구축 **완료**. Phase 2 진입 준비 중.

## 최근 의사결정
- 2026-06-02: 모노레포 구조 채택 (frontend/ + backend/) — 외부 공개 + 웹/API 병행 요건
- 2026-06-02: AI 엔진으로 Claude Vision API 선택 — 디자인 가이드 텍스트와 이미지 비교에 최적
- 2026-06-02: 배포 전략 — Railway(백엔드) + Vercel(프론트엔드)
- 2026-06-02: PDF 디자인 가이드 처리 방식 — **Option A 채택**: 규칙 텍스트 추출 후 JSON 저장, 채점 시 규칙+이미지를 Claude Vision에 전달 (매번 PDF 변환 불필요)
- 2026-06-02: 채점 구조 — 5개 항목 × 20점 = 100점 / 합격선 70점

## 세션 1 완료 내역
- PDF 디자인 가이드 분석: 메인컬러 4종, 서브컬러 5카테고리, 타이포그래피, 레이아웃 규칙 추출
- `backend/src/data/design_guide.json`: 5개 채점 항목 정의
- `backend/src/services/guide_loader.py`: JSON 가이드 로더 (lru_cache)
- `backend/src/services/scorer.py`: Claude Vision 채점 (base64, 3회 재시도, 60s 타임아웃)
- `backend/src/api/score.py`: POST /api/score (파일 검증 → 채점 → JSON 반환)
- `frontend/app/page.tsx`: 업로드 폼 + 항목별 결과 표시 (client component)
- `npm install` 완료, `next build` 빌드 성공, pytest 2/2 통과

## 확정된 채점 항목 (PDF 기준)
1. **기업 로고 및 심볼** (20점) — atomy美 존재, 색상(#00B5EF), 크기(12~20%), 위치
2. **브랜드 컬러 준수** (20점) — 메인/서브 컬러, 컬러박스 존재·크기·색상, 인증마크 컬러
3. **폰트 및 타이포그래피** (20점) — 국문>영문 크기, stroke 적용, 흰색 내용량 표시
4. **필수 디자인 요소** (20점) — 로고, 제품명, 인증마크, 내용량, 컨셉 이미지 5종
5. **전체 레이아웃 균형** (20점) — 여백 균일, 이미지 비율(30~45%), 미니멀 스타일

## 미해결 항목
- [ ] `.env` 파일에 ANTHROPIC_API_KEY 설정 후 실제 채점 E2E 테스트 필요
- [ ] 사용자 인증 여부 미결정 (현재: 공개 접근)

## 다음 세션 시작 시 참고
1. `.env.example`을 복사해 `.env` 생성 후 ANTHROPIC_API_KEY 입력
2. `cd backend && uvicorn src.main:app --reload` 실행
3. 실제 이미지 업로드 테스트 → 채점 품질 검증
4. Phase 2 작업은 `/rpi` 로 시작
