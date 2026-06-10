"""프로젝트 전역 상수 — 매직 넘버 대신 이 파일의 상수를 사용하세요."""

# 이미지 처리
MAX_IMAGE_SIZE_MB = 10
ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"]

# API 호출
API_TIMEOUT_SEC = 60
MAX_RETRIES = 3
RETRY_DELAY_SEC = 1.0

# 채점
MIN_SCORE = 0
MAX_SCORE = 100
SCORE_PASS_THRESHOLD = 90   # 90점 이상 합격
SCORE_REVIEW_THRESHOLD = 76  # 76~89점 조정/협의 필요
