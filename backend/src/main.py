"""atomy-design-checker 백엔드 진입점."""
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.generate import router as generate_router
from src.api.score import router as score_router
from src.config.validate_env import validate_env

# backend/ 기준으로 ../.env 로드 (프로젝트 루트)
load_dotenv(Path(__file__).parent.parent.parent / ".env")

# 앱 시작 전 필수 환경변수 검증
validate_env()

app = FastAPI(
    title="Atomy Design Checker API",
    description="애터미 패키지 디자인 가이드 준수도 자동 채점 서비스",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(score_router)
app.include_router(generate_router)


@app.get("/health")
async def health_check():
    """헬스 체크 엔드포인트."""
    return {"status": "ok", "service": "atomy-design-checker"}
