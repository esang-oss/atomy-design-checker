"""앱 시작 시 필수 환경변수 검증 — 누락 시 즉시 실패(fail-fast)."""
import os
import sys

REQUIRED_VARS = [
    ("GEMINI_API_KEY", "Gemini Vision API 호출용 키"),
]

def validate_env() -> None:
    """필수 환경변수가 모두 설정되어 있는지 검증한다."""
    missing = [
        f"  - {name}: {desc}"
        for name, desc in REQUIRED_VARS
        if not os.getenv(name)
    ]
    if missing:
        print("❌ 필수 환경변수가 누락되었습니다:", file=sys.stderr)
        print("\n".join(missing), file=sys.stderr)
        print("\n.env.example을 참고하여 .env 파일을 설정하세요.", file=sys.stderr)
        sys.exit(1)
