"""POST /api/generate — 애터미 가이드 기반 패키지 디자인 이미지 생성 엔드포인트."""
import io
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from src.services.designer import generate_design

router = APIRouter()


@router.post("/api/generate")
async def generate_design_image(
    category: str = Form(...),
    packaging_type: str = Form("단박스"),
    product_name_ko: str = Form(...),
    product_name_en: str = Form(...),
    copy_text: str = Form(""),
    concept_color: str = Form("#E8A598"),
    content_amount: str = Form(""),
    functional_desc: str = Form(""),
    width_mm: float = Form(100.0),
    height_mm: float = Form(150.0),
    product_image: Optional[UploadFile] = File(None),
) -> StreamingResponse:
    """입력 정보를 기반으로 애터미 가이드에 맞는 패키지 디자인 PNG를 반환한다."""
    product_image_bytes = None
    if product_image and product_image.filename:
        product_image_bytes = await product_image.read()

    try:
        image_bytes = generate_design(
            category=category,
            packaging_type=packaging_type,
            product_name_ko=product_name_ko,
            product_name_en=product_name_en,
            copy_text=copy_text,
            concept_color=concept_color,
            content_amount=content_amount,
            functional_desc=functional_desc,
            product_image_bytes=product_image_bytes,
            width_mm=width_mm,
            height_mm=height_mm,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"디자인 생성 중 오류가 발생했습니다: {str(e)}")

    return StreamingResponse(
        io.BytesIO(image_bytes),
        media_type="image/png",
        headers={"Content-Disposition": "inline; filename=\"atomy_design.png\""},
    )
