"""POST /api/score — 패키지 디자인 이미지 채점 엔드포인트."""
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from src.config.constants import ALLOWED_IMAGE_TYPES, MAX_IMAGE_SIZE_MB
from src.services.scorer import score_design

router = APIRouter()

VALID_CATEGORIES = [
    "뷰티-앱솔루트", "뷰티-스탠다드", "뷰티-색조",
    "헤어바디-앱솔루트", "헤어바디-스탠다드", "헤어에센스", "옴므",
    "건강기능식품", "식품", "리빙",
]


# 단상자/단박스 둘 다 허용 (create 페이지는 단상자, check 페이지는 단박스 사용)
VALID_PACKAGING_TYPES = ["단박스", "단상자", "용기", "파우치"]
PACKAGING_NORMALIZE = {"단상자": "단박스"}  # 내부적으로 통일


@router.post("/api/score")
async def score_design_image(
    image: UploadFile = File(...),
    category: str = Form(...),
    is_export: bool = Form(False),
    packaging_type: str = Form(""),
    language: str = Form("ko"),
) -> dict:
    """패키지 디자인 이미지를 업로드받아 채점 결과를 반환한다."""
    if category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"유효하지 않은 카테고리: {category}.",
        )
    if image.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"지원하지 않는 파일 형식: {image.content_type}. 지원 형식: JPG, PNG, WEBP",
        )

    contents = await image.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_IMAGE_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"파일 크기({size_mb:.1f}MB)가 {MAX_IMAGE_SIZE_MB}MB를 초과합니다.",
        )

    # 단상자 → 단박스 정규화
    packaging_type = PACKAGING_NORMALIZE.get(packaging_type, packaging_type)

    if packaging_type and packaging_type not in VALID_PACKAGING_TYPES:
        raise HTTPException(status_code=400, detail=f"유효하지 않은 용기 종류: {packaging_type}")

    try:
        result = await score_design(contents, image.content_type, category, is_export, packaging_type, language)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"채점 중 오류가 발생했습니다: {str(e)}")

    return result
