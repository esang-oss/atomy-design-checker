# Checklist — atomy-design-checker
> 최종 업데이트: 2026-06-02 (세션 1)

## Phase 1: 기반 구축
- [x] 백엔드 FastAPI 기본 구조 세팅 (`/health` 엔드포인트, CORS, 환경변수 검증)
- [x] 프론트엔드 Next.js 기본 구조 세팅 (layout, page, tsconfig, next.config.ts)
- [x] 디자인 가이드 데이터 구조 정의 (`backend/src/data/design_guide.json` — PDF에서 추출, 5항목 × 20점)
- [x] 이미지 업로드 API 엔드포인트 구현 (`POST /api/score` — 파일 검증 + Claude Vision 채점)
- [x] Claude Vision API 연동 구현 (`scorer.py` — base64 전송, 3회 재시도, 60s 타임아웃)
- [x] 웹 UI — 이미지 업로드 + 결과 표시 (`frontend/app/page.tsx`)

## Phase 2: 핵심 기능
- [ ] `.env` 파일 생성 후 실제 API 키로 End-to-End 채점 테스트
- [ ] 채점 결과 Swagger UI 문서화 확인 (`/docs`)
- [ ] 채점 이력 저장 기능 (선택)

## Phase 3: 배포 & 검증
- [ ] Railway 백엔드 배포
- [ ] Vercel 프론트엔드 배포
- [ ] 실제 디자인 이미지 5종으로 정확도 검증
- [ ] 외부 사용자 테스트
