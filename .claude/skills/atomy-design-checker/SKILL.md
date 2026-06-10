---
name: atomy-design-checker
description: 디자인 채점, 이미지 분석, 가이드 비교 관련 작업 시 활성화
---

# atomy-design-checker 전용 규칙

## 데이터 규칙
- 이미지는 항상 크기(MAX_IMAGE_SIZE_MB)와 타입(ALLOWED_IMAGE_TYPES) 검증 후 처리
- 채점 점수는 0~100 정수로만 반환, None이면 "채점 불가"로 표기
- 디자인 가이드 기준 항목별로 점수를 분리하여 기록 (총점 + 항목별)

## 코드 규칙
- services/ 도메인에서만 Claude Vision API를 호출한다 (api/에서 직접 호출 금지)
- api/ 라우터는 요청 수신과 응답 반환만 담당, 비즈니스 로직은 services/로 위임
- 채점 결과는 반드시 한국어로 피드백 작성

## 외부 API 규칙
- Claude Vision API: MAX_RETRIES(3회) + RETRY_DELAY_SEC(1초) 재시도 로직 필수
- 타임아웃: API_TIMEOUT_SEC(60초) 적용
- 이미지 base64 인코딩 후 전송 (URL 방식 사용 금지 — 외부 접근 불가 환경 대비)
