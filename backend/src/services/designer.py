"""PIL 기반 애터미 패키지 디자인 템플릿 생성.

사용자가 입력한 실제 제품 치수(mm)를 기반으로 캔버스를 생성하고,
모든 요소(마진·폰트·이미지·컬러박스)를 캔버스 크기에 비례하여 배치합니다.

캔버스 계산:
  - 최대 픽셀 = 900px (긴 변 기준)
  - 비율은 width_mm / height_mm 그대로 유지
  - 가로 > 세로 → 가로형 레이아웃
  - 세로 ≥ 가로 → 세로형 레이아웃

여백 MG = min(W, H) × 0.12  (약 3× 이상)
"""
import io
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

ASSETS_DIR = Path(__file__).parent.parent / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGOS_DIR = ASSETS_DIR / "logos"

ATOMY_BLUE = (0, 181, 239)
ATOMY_DARK_GRAY = (110, 110, 110)
ATOMY_LIGHT_GRAY = (153, 157, 160)
WHITE = (255, 255, 255)
LIVING_CONCEPT = (170, 218, 222)  # PANTONE 317C — 리빙 강제 컨셉컬러

MAX_PX = 900  # 긴 변 최대 픽셀


def _darken(color: Tuple, factor: float = 0.78) -> Tuple:
    """컨셉컬러를 factor 비율로 진하게 만들어 서브컬러를 생성한다."""
    return tuple(max(0, int(c * factor)) for c in color)


def _category_flags(category: str) -> Tuple[bool, bool, bool]:
    """카테고리 플래그 반환: (is_food, is_living, is_beauty)."""
    is_food = any(k in category for k in ("식품", "건강기능식품"))
    is_living = "리빙" in category
    is_beauty = any(k in category for k in ("뷰티", "색조", "헤어", "옴므"))
    return is_food, is_living, is_beauty


# ─── 캔버스 계산 ─────────────────────────────────────────────────


def _canvas_size(width_mm: float, height_mm: float) -> Tuple[int, int]:
    """mm 치수를 픽셀로 변환한다 (긴 변 = MAX_PX)."""
    scale = MAX_PX / max(width_mm, height_mm)
    W = max(200, int(round(width_mm * scale)))
    H = max(200, int(round(height_mm * scale)))
    return W, H


def _mg(W: int, H: int) -> int:
    """여백을 캔버스에 비례해 계산한다."""
    return max(20, int(min(W, H) * 0.12))


def _fsize(base: int, ratio: float, min_px: int = 10) -> int:
    """폰트 크기를 캔버스 기준 비율로 계산한다."""
    return max(min_px, int(base * ratio))


# ─── 유틸 ────────────────────────────────────────────────────────


def _font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    files = {"medium": "Atomy-Medium.otf", "light": "Atomy-Light.otf", "bold": "Atomy-Bold.otf"}
    try:
        return ImageFont.truetype(str(FONTS_DIR / files.get(weight, "Atomy-Medium.otf")), size)
    except Exception:
        return ImageFont.load_default()


def _rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _load_logo(width: int) -> Optional[Image.Image]:
    """항상 스탠다드 atomy美 로고만 로드한다 (앱솔루트 로고와 혼용 방지)."""
    try:
        path = LOGOS_DIR / LOGO_STANDARD
        logo = Image.open(path).convert("RGBA")
        h = int(logo.height * (width / logo.width))
        return logo.resize((width, h), Image.LANCZOS)
    except Exception:
        return None


def _load_logo_capped(logo_file: str, W: int, H: int,
                      scale_w: float, max_h_ratio: float = 0.15) -> Optional[Image.Image]:
    """로고를 가로폭 scale_w로 로드하되 높이가 H*max_h_ratio를 넘지 않도록 캡."""
    logo = _load_logo_named(logo_file, int(W * scale_w))
    if not logo:
        return None
    max_h = int(H * max_h_ratio)
    if logo.height > max_h:
        new_w = int(logo.width * (max_h / logo.height))
        logo = logo.resize((new_w, max_h), Image.LANCZOS)
    return logo


def _paste(canvas: Image.Image, overlay: Image.Image, x: int, y: int) -> None:
    mask = overlay.split()[3] if overlay.mode == "RGBA" else None
    canvas.paste(overlay, (x, y), mask)


def _wrap(text: str, font: ImageFont.FreeTypeFont,
          max_w: int, draw: ImageDraw.ImageDraw) -> List[str]:
    lines, cur = [], ""
    for ch in text:
        if draw.textbbox((0, 0), cur + ch, font=font)[2] > max_w and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines or [""]


def _put_center(draw: ImageDraw.ImageDraw, lines: List[str],
                cx: int, y: int, font: ImageFont.FreeTypeFont,
                fill: Tuple, lh: int) -> int:
    """각 줄을 cx 기준 가운데 정렬로 그린다."""
    for line in lines:
        lw = draw.textbbox((0, 0), line, font=font)[2]
        draw.text((cx - lw // 2, y), line, font=font, fill=fill)
        y += lh
    return y


def _put_left(draw: ImageDraw.ImageDraw, lines: List[str],
              x: int, y: int, font: ImageFont.FreeTypeFont,
              fill: Tuple, lh: int) -> int:
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += lh
    return y


def _smart_split_ko(text: str, font: ImageFont.FreeTypeFont,
                    max_w: int, draw: ImageDraw.ImageDraw) -> List[str]:
    """한글 제품명: 한 줄에 들어가면 그대로, 초과하면 첫 단어('애터미') 뒤에서 줄바꿈."""
    if draw.textbbox((0, 0), text, font=font)[2] <= max_w:
        return [text]
    parts = text.split(" ", 1)
    if len(parts) == 2:
        return [parts[0]] + _wrap(parts[1], font, max_w, draw)
    return _wrap(text, font, max_w, draw)


def _smart_split_en(text: str, font: ImageFont.FreeTypeFont,
                    max_w: int, draw: ImageDraw.ImageDraw) -> List[str]:
    """영문 제품명: 한 줄에 들어가면 그대로, 초과하면 'ATOMY' 뒤에서 줄바꿈."""
    text_u = text.upper()
    if draw.textbbox((0, 0), text_u, font=font)[2] <= max_w:
        return [text_u]
    parts = text_u.split(" ", 1)
    if len(parts) == 2:
        return [parts[0]] + _wrap(parts[1], font, max_w, draw)
    return _wrap(text_u, font, max_w, draw)


def _draw_amount_bottom(draw: ImageDraw.ImageDraw, content_amount: str,
                        font: ImageFont.FreeTypeFont, lh: int,
                        x: int, max_w: int, bottom_y: int, fill: Tuple) -> None:
    """내용량을 bottom_y 기준 하단 정렬로 그린다."""
    lines = []
    for raw in content_amount.replace("\\n", "\n").split("\n"):
        raw = raw.strip()
        if raw:
            lines.extend(_wrap(raw, font, max_w, draw))
    total_h = len(lines) * lh
    y = bottom_y - total_h
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += lh


def _fit_image(data: bytes, max_w: int, max_h: int) -> Optional[Image.Image]:
    try:
        p = Image.open(io.BytesIO(data)).convert("RGBA")
        p.thumbnail((max_w, max_h), Image.LANCZOS)
        return p
    except Exception:
        return None


# ─── 세로형 레이아웃 (H ≥ W) ─────────────────────────────────────


def _portrait(
    W: int, H: int,
    product_name_ko: str, product_name_en: str, copy_text: str,
    concept: Tuple, content_amount: str, functional_desc: str,
    product_image_bytes: Optional[bytes], category: str,
) -> bytes:
    MG = _mg(W, H)
    base = min(W, H)
    is_food, is_living, is_beauty = _category_flags(category)

    # 리빙: 컨셉컬러 강제 적용
    if is_living:
        concept = LIVING_CONCEPT

    CB_H = H // 4
    CB_Y = H - CB_H

    img = Image.new("RGB", (W, H), WHITE)
    draw = ImageDraw.Draw(img)
    draw.rectangle([(0, CB_Y), (W, H)], fill=concept)

    # 로고 (우측 상단, 가로폭 20%)
    logo_w = int(W * 0.20)
    logo = _load_logo(logo_w)
    logo_bottom = MG
    if logo:
        _paste(img, logo, W - logo_w - MG, MG)
        logo_bottom = MG + logo.height

    TEXT_W = W - MG * 2
    y = logo_bottom + int(base * 0.03)
    GAP = int(base * 0.022)   # 텍스트 블록 사이 일관된 여백

    if is_living:
        # ── 리빙: 국문 → 영문 → 구분선(제품명 너비) → 카피 순 ──
        sz_ko = _fsize(base, 0.10, 28)
        f_ko = _font("medium", sz_ko)
        ko_words = product_name_ko.split(" ", 1)
        ko_first_lines = [ko_words[0]]
        ko_rest_lines: List[str] = []
        if len(ko_words) > 1:
            ko_rest_lines = _smart_split_ko(ko_words[1], f_ko, TEXT_W, draw)
        y = _put_left(draw, ko_first_lines, MG, y, f_ko, ATOMY_BLUE, int(sz_ko * 1.15))
        if ko_rest_lines:
            y = _put_left(draw, ko_rest_lines, MG, y, f_ko, ATOMY_DARK_GRAY, int(sz_ko * 1.15))
        # 제품명 실제 최대 너비 계산
        all_ko_lines = ko_first_lines + ko_rest_lines
        ko_max_w = max(draw.textbbox((0, 0), ln, font=f_ko)[2] for ln in all_ko_lines)
        y += GAP
        sz_en = _fsize(base, 0.050, 18)
        f_en = _font("medium", sz_en)
        y = _put_left(draw, _smart_split_en(product_name_en, f_en, TEXT_W, draw),
                      MG, y, f_en, ATOMY_DARK_GRAY, int(sz_en * 1.35))
        y += GAP // 2
        # 구분선: 제품명(국문) 끝까지만
        draw.line([(MG, y), (MG + ko_max_w, y)], fill=ATOMY_LIGHT_GRAY, width=1)
        y += GAP

    elif is_food or is_beauty:
        # ── 식품·건강기능식품·뷰티·헤어바디: 영문 → 국문 순 ──
        sz_en = _fsize(base, 0.050, 18)
        f_en = _font("medium", sz_en)
        y = _put_left(draw, _smart_split_en(product_name_en, f_en, TEXT_W, draw),
                      MG, y, f_en, concept, int(sz_en * 1.35))
        y += GAP
        ko_color = _darken(concept, 0.78)
        sz_ko = _fsize(base, 0.11, 30)
        f_ko = _font("medium", sz_ko)
        ko_lines = _smart_split_ko(product_name_ko, f_ko, TEXT_W, draw)
        if len(ko_lines) > 2:
            sz_ko = _fsize(base, 0.085, 24)
            f_ko = _font("medium", sz_ko)
            ko_lines = _smart_split_ko(product_name_ko, f_ko, TEXT_W, draw)
        y = _put_left(draw, ko_lines, MG, y, f_ko, ko_color, int(sz_ko * 1.15))
        y += GAP

    else:
        sz_en = _fsize(base, 0.050, 18)
        f_en = _font("medium", sz_en)
        y = _put_left(draw, _smart_split_en(product_name_en, f_en, TEXT_W, draw),
                      MG, y, f_en, concept, int(sz_en * 1.35))
        y += GAP
        sz_ko = _fsize(base, 0.082, 24)
        f_ko = _font("medium", sz_ko)
        ko_lines = _smart_split_ko(product_name_ko, f_ko, TEXT_W, draw)
        if len(ko_lines) > 3:
            sz_ko = _fsize(base, 0.065, 20)
            f_ko = _font("medium", sz_ko)
            ko_lines = _smart_split_ko(product_name_ko, f_ko, TEXT_W, draw)
        y = _put_left(draw, ko_lines, MG, y, f_ko, _darken(concept, 0.78), int(sz_ko * 1.15))
        y += GAP

    # 카피
    sz_copy = _fsize(base, 0.054, 16)   # 카피 2배
    f_copy = _font("medium", sz_copy)
    y = _put_left(draw, _wrap(copy_text, f_copy, TEXT_W, draw),
                  MG, y, f_copy, ATOMY_DARK_GRAY, int(sz_copy * 1.4))

    if functional_desc:
        sz_func = _fsize(base, 0.022, 8)
        f_func = _font("light", sz_func)
        y += GAP // 3
        _put_left(draw, _wrap(functional_desc, f_func, TEXT_W, draw),
                  MG, y, f_func, ATOMY_LIGHT_GRAY, int(sz_func * 1.4))

    # ── 이미지: 컬러박스에 반반 걸침 ────────────────────────
    if product_image_bytes:
        p = _fit_image(product_image_bytes, int(W * 0.42), int(H * 0.40))
        if p:
            xi = W - p.width - MG
            yi = CB_Y - p.height // 2
            yi = max(logo_bottom + 5, min(yi, H - p.height - 5))
            _paste(img, p, xi, yi)

    # 내용량: 하단 정렬 (여백 유지)
    sz_amt = _fsize(base, 0.027 if (is_food or is_living) else 0.054, 9)
    f_amt = _font("medium", sz_amt)
    lh_amt = int(sz_amt * 1.5)
    _draw_amount_bottom(draw, content_amount, f_amt, lh_amt,
                        MG, W - MG * 2, H - MG // 2, WHITE)

    buf = io.BytesIO()
    img.save(buf, format="PNG", dpi=(150, 150))
    buf.seek(0)
    return buf.getvalue()


# ─── 가로형 레이아웃 (W > H) ─────────────────────────────────────


def _landscape(
    W: int, H: int,
    product_name_ko: str, product_name_en: str, copy_text: str,
    concept: Tuple, content_amount: str, functional_desc: str,
    product_image_bytes: Optional[bytes], category: str,
) -> bytes:
    MG = _mg(W, H)
    base = min(W, H)
    is_food, is_living, is_beauty = _category_flags(category)

    if is_living:
        concept = LIVING_CONCEPT

    CB_H = H // 3
    CB_Y = H - CB_H

    img = Image.new("RGB", (W, H), WHITE)
    draw = ImageDraw.Draw(img)
    draw.rectangle([(0, CB_Y), (W, H)], fill=concept)

    logo_w = int(W * 0.12)
    logo = _load_logo(logo_w)
    logo_bottom = MG
    if logo:
        _paste(img, logo, W - logo_w - MG, MG)
        logo_bottom = MG + logo.height

    TEXT_W = int(W * 0.52) - MG
    y = logo_bottom + int(base * 0.03)
    GAP = int(base * 0.022)

    if is_living:
        sz_ko = _fsize(base, 0.10, 28)
        f_ko = _font("medium", sz_ko)
        ko_words = product_name_ko.split(" ", 1)
        ko_first_l = [ko_words[0]]
        ko_rest_l: List[str] = []
        if len(ko_words) > 1:
            ko_rest_l = _smart_split_ko(ko_words[1], f_ko, TEXT_W, draw)
        y = _put_left(draw, ko_first_l, MG, y, f_ko, ATOMY_BLUE, int(sz_ko * 1.15))
        if ko_rest_l:
            y = _put_left(draw, ko_rest_l, MG, y, f_ko, ATOMY_DARK_GRAY, int(sz_ko * 1.15))
        ko_max_l = max(draw.textbbox((0, 0), ln, font=f_ko)[2] for ln in ko_first_l + ko_rest_l)
        y += GAP
        sz_en = _fsize(base, 0.050, 18)
        f_en = _font("medium", sz_en)
        y = _put_left(draw, _smart_split_en(product_name_en, f_en, TEXT_W, draw),
                      MG, y, f_en, ATOMY_DARK_GRAY, int(sz_en * 1.35))
        y += GAP // 2
        draw.line([(MG, y), (MG + ko_max_l, y)], fill=ATOMY_LIGHT_GRAY, width=1)
        y += GAP

    elif is_food or is_beauty:
        sz_en = _fsize(base, 0.050, 18)
        f_en = _font("medium", sz_en)
        y = _put_left(draw, _smart_split_en(product_name_en, f_en, TEXT_W, draw),
                      MG, y, f_en, concept, int(sz_en * 1.35))
        y += GAP
        ko_color = _darken(concept, 0.78)
        sz_ko = _fsize(base, 0.10, 28)
        f_ko = _font("medium", sz_ko)
        ko_lines = _smart_split_ko(product_name_ko, f_ko, TEXT_W, draw)
        if len(ko_lines) > 2:
            sz_ko = _fsize(base, 0.080, 22)
            f_ko = _font("medium", sz_ko)
            ko_lines = _smart_split_ko(product_name_ko, f_ko, TEXT_W, draw)
        y = _put_left(draw, ko_lines, MG, y, f_ko, ko_color, int(sz_ko * 1.15))
        y += GAP

    else:
        sz_en = _fsize(base, 0.050, 18)
        f_en = _font("medium", sz_en)
        y = _put_left(draw, _smart_split_en(product_name_en, f_en, TEXT_W, draw),
                      MG, y, f_en, concept, int(sz_en * 1.35))
        y += GAP
        sz_ko = _fsize(base, 0.074, 22)
        f_ko = _font("medium", sz_ko)
        ko_lines = _smart_split_ko(product_name_ko, f_ko, TEXT_W, draw)
        if len(ko_lines) > 3:
            sz_ko = _fsize(base, 0.058, 18)
            f_ko = _font("medium", sz_ko)
            ko_lines = _smart_split_ko(product_name_ko, f_ko, TEXT_W, draw)
        y = _put_left(draw, ko_lines, MG, y, f_ko, _darken(concept, 0.78), int(sz_ko * 1.15))
        y += GAP

    sz_copy = _fsize(base, 0.025, 8)
    f_copy = _font("medium", sz_copy)
    y = _put_left(draw, _wrap(copy_text, f_copy, TEXT_W, draw),
                  MG, y, f_copy, ATOMY_DARK_GRAY, int(sz_copy * 1.4))

    if functional_desc:
        sz_func = _fsize(base, 0.020, 7)
        f_func = _font("light", sz_func)
        y += GAP // 3
        _put_left(draw, _wrap(functional_desc, f_func, TEXT_W, draw),
                  MG, y, f_func, ATOMY_LIGHT_GRAY, int(sz_func * 1.4))

    # 이미지: 컬러박스에 반반 걸침
    if product_image_bytes:
        p = _fit_image(product_image_bytes, int(W * 0.32), int(H * 0.55))
        if p:
            xi = W - p.width - MG
            yi = CB_Y - p.height // 2
            yi = max(logo_bottom + 5, min(yi, H - p.height - 5))
            _paste(img, p, xi, yi)

    # 내용량: 하단 정렬 (여백 유지)
    sz_amt = _fsize(base, 0.025 if (is_food or is_living) else 0.050, 8)
    f_amt = _font("medium", sz_amt)
    _draw_amount_bottom(draw, content_amount, f_amt, int(sz_amt * 1.5),
                        MG, W - MG * 2, H - MG // 2, WHITE)

    buf = io.BytesIO()
    img.save(buf, format="PNG", dpi=(150, 150))
    buf.seek(0)
    return buf.getvalue()


# ─── 뷰티 레이아웃 ───────────────────────────────────────────────
# 가이드 근거: 2021 애터미 패키지 디자인 가이드 2/2 (Beauty 섹션)
# 스탠다드: atomy美 로고 / 앱솔루트: ATOMY ABSOLUTE 로고 (Asset 1.png)
# 단상자: Line Box 포함 / 용기·파우치: 세로 선형 레이아웃

LOGO_STANDARD        = "20191128_애터미 리뉴얼 로SDFSD고_1.png"  # atomy美 (582×582) — 식품·헤어 등
LOGO_ABSOLUTE        = "Asset 1.png"                              # ATOMY ABSOLUTE (607×313)
LOGO_BEAUTY_STANDARD = "Asset 2.png"                              # ATOMY 텍스트 워드마크 (592×105) — 스탠다드 뷰티
GOLD = (164, 132, 70)   # 앱솔루트 골드 근사값


def _load_logo_named(filename: str, width: int) -> Optional[Image.Image]:
    """지정 파일명의 로고를 width 픽셀로 로드한다."""
    path = LOGOS_DIR / filename
    try:
        logo = Image.open(path).convert("RGBA")
        h = int(logo.height * (width / logo.width))
        return logo.resize((width, h), Image.LANCZOS)
    except Exception:
        return None


def _beauty_render(  # noqa: C901
    W: int, H: int,
    product_name_ko: str, product_name_en: str, copy_text: str,
    concept: Tuple, content_amount: str, functional_desc: str,
    product_image_bytes: Optional[bytes], category: str,
    packaging_type: str,
) -> bytes:
    """뷰티·헤어바디 디자인 생성 — 가이드 레이아웃 기준.

    스탠다드 단상자 (p.14·16): ATOMY 텍스트 BI(50%) + Line Box(컨셉컬러 1.7pt 안에 모든 텍스트)
    앱솔루트 단상자 (p.10·12): ATOMY ABSOLUTE BI(50%) + Line Box(금박 2.0pt, 세로 33%)
    스탠다드 용기   (p.13·15): ATOMY 텍스트 BI(25%) + 세로 구분선 + 텍스트
    앱솔루트 용기   (p.9·11) : ATOMY ABSOLUTE BI(50%) + 텍스트 세로 배열
    색조라인        (p.17~22): BI 로고(컨셉컬러/은박) + 영문제품명 + 라인 + 카피 + 내용량
    """
    MG = _mg(W, H)
    base = min(W, H)
    GAP = int(base * 0.025)

    is_abs      = "앱솔루트" in category
    is_color    = "색조" in category
    is_hair     = "헤어" in category or "옴므" in category  # 헤어바디·헤어에센스·옴므
    is_homme    = "옴므" in category
    is_essence  = "에센스" in category
    is_container = packaging_type in ("용기", "파우치")

    # 색상 설정
    # 헤어에센스: Pantone 2116C (테라코타) — 가이드 p.31·32
    if is_essence and concept == (232, 165, 152):  # 기본값이면 에센스 전용 컬러 적용
        concept = (194, 115, 74)  # Pantone 2116C 근사값
    main_color = GOLD if is_abs else concept
    sub_color  = _darken(main_color, 0.80)

    img  = Image.new("RGB", (W, H), WHITE)
    draw = ImageDraw.Draw(img)

    # ── 로고 선택 및 배치 ─────────────────────────────────────────
    # 앱솔루트: Asset 1 (ATOMY ABSOLUTE, 607×313)
    # 스탠다드·색조: Asset 2 (ATOMY 텍스트, 592×105) — 가이드 50% 기준
    # 용기는 25% 기준
    if is_abs:
        logo_file  = LOGO_ABSOLUTE
        logo_scale = 0.50
    else:
        logo_file  = LOGO_BEAUTY_STANDARD
        logo_scale = 0.25 if is_container else 0.50

    # 높이 캡: H×12%(단상자) or H×10%(용기)
    max_h_r = 0.10 if is_container else 0.12
    logo = _load_logo_capped(logo_file, W, H, logo_scale, max_h_ratio=max_h_r)
    logo_bottom = MG
    if logo:
        # 로고: 가운데 정렬 (뷰티·헤어바디 공통)
        logo_x = (W - logo.width) // 2
        _paste(img, logo, logo_x, MG)
        logo_bottom = MG + logo.height

    TEXT_W = W - MG * 2
    CX     = W // 2   # 텍스트 가운데 정렬 기준점 (뷰티용)
    y      = logo_bottom + GAP

    # ═══════════════════════════════════════════════════════════════
    # 앱솔루트 단상자 — Line Box (금박, 2.0pt, 세로 33%)
    # 가이드 p.10·12
    # ═══════════════════════════════════════════════════════════════
    if is_abs and not is_container:
        lb_h  = int(H * 0.33)
        # 헤어바디-앱솔루트: 2.4pt / 뷰티-앱솔루트: 2.0pt
        lb_sw = max(2, int(min(W, H) * (0.004 if is_hair else 0.003)))
        lb_y  = y
        lb_x  = MG
        lb_w  = W - MG * 2
        draw.rectangle([(lb_x, lb_y), (lb_x + lb_w, lb_y + lb_h)],
                       outline=GOLD, width=lb_sw)

        ib_mg = lb_sw + max(8, int(lb_w * 0.05))
        ib_w  = lb_w - ib_mg * 2
        iy    = lb_y + ib_mg

        # 라인명 (작게, 골드)
        sz_ln = _fsize(base, 0.028, 9)
        f_ln  = _font("light", sz_ln)
        iy = _put_left(draw, _wrap(product_name_en.upper(), f_ln, ib_w, draw),
                       lb_x + ib_mg, iy, f_ln, GOLD, int(sz_ln * 1.3))
        iy += int(GAP * 0.5)

        # 영문 제품명 (크게, 골드)
        sz_en = _fsize(base, 0.055, 16)
        f_en  = _font("medium", sz_en)
        iy = _put_left(draw, _smart_split_en(product_name_en, f_en, ib_w, draw),
                       lb_x + ib_mg, iy, f_en, GOLD, int(sz_en * 1.2))
        iy += int(GAP * 0.4)

        # 국문 제품명 (골드, 중간)
        sz_ko = _fsize(base, 0.040, 12)
        f_ko  = _font("medium", sz_ko)
        iy = _put_left(draw, _smart_split_ko(product_name_ko, f_ko, ib_w, draw),
                       lb_x + ib_mg, iy, f_ko, GOLD, int(sz_ko * 1.2))
        iy += int(GAP * 0.35)

        # 카피 (골드, 작게)
        sz_cp = _fsize(base, 0.026, 8)
        f_cp  = _font("light", sz_cp)
        _put_left(draw, _wrap(copy_text, f_cp, ib_w, draw),
                  lb_x + ib_mg, iy, f_cp, GOLD, int(sz_cp * 1.3))

    # ═══════════════════════════════════════════════════════════════
    # 앱솔루트 용기 — 로고 + 세로 배열
    # 가이드 p.9·11
    # ═══════════════════════════════════════════════════════════════
    elif is_abs and is_container:
        # 라인명
        sz_ln = _fsize(base, 0.028, 9)
        f_ln  = _font("light", sz_ln)
        y = _put_left(draw, _wrap(product_name_en.upper(), f_ln, TEXT_W, draw),
                      MG, y, f_ln, GOLD, int(sz_ln * 1.3))
        y += int(GAP * 0.5)

        # 영문 제품명 — 헤어바디 앱솔루트 용기: 20pt 이상 (뷰티보다 훨씬 큼, 가이드 p.24·25)
        sz_en = _fsize(base, 0.085 if is_hair else 0.060, 22)
        f_en  = _font("medium", sz_en)
        y = _put_left(draw, _smart_split_en(product_name_en, f_en, TEXT_W, draw),
                      MG, y, f_en, GOLD, int(sz_en * 1.2))
        y += int(GAP * 0.4)

        # 국문
        sz_ko = _fsize(base, 0.040, 12)
        f_ko  = _font("medium", sz_ko)
        y = _put_left(draw, _smart_split_ko(product_name_ko, f_ko, TEXT_W, draw),
                      MG, y, f_ko, GOLD, int(sz_ko * 1.2))
        y += int(GAP * 0.4)

        # 카피
        sz_cp = _fsize(base, 0.054, 14)
        f_cp  = _font("light", sz_cp)
        _put_left(draw, _wrap(copy_text, f_cp, TEXT_W, draw),
                  MG, y, f_cp, ATOMY_DARK_GRAY, int(sz_cp * 1.35))

    # ═══════════════════════════════════════════════════════════════
    # 스탠다드·색조 단상자 — ATOMY 텍스트 로고 + Line Box (컨셉컬러 1.7pt)
    # 가이드 p.14·16·18·20·22
    # Line Box 안에 라인명 + 영문품목명 + 구분선 + 카피 + 내용량 전부 배치
    # ═══════════════════════════════════════════════════════════════
    elif not is_container:
        lb_sw  = max(1, int(min(W, H) * 0.002))   # 1.7pt 이하
        lb_x   = MG
        lb_y   = y
        # 옴므: 가이드 가로폭 70% 이하 / 나머지: 전체 폭 (가이드 p.35)
        lb_w   = int((W - MG * 2) * (0.70 if is_homme else 1.0))
        lb_h   = H - y - MG                        # 나머지 전체 높이
        draw.rectangle([(lb_x, lb_y), (lb_x + lb_w, lb_y + lb_h)],
                       outline=concept, width=lb_sw)

        ib_mg  = lb_sw + max(8, int(lb_w * 0.05))
        ib_w   = lb_w - ib_mg * 2
        iy     = lb_y + ib_mg

        # 텍스트 정렬 기준:
        # 헤어바디-스탠다드·에센스·옴므 = 좌측 (의무)
        # 헤어바디-앱솔루트 = 가운데 허용
        # 뷰티 전체 = 가운데
        box_cx    = lb_x + ib_mg + ib_w // 2
        use_left  = is_hair and not is_abs   # 헤어바디-스탠다드·에센스·옴므만 좌측 의무
        put_txt   = _put_left if use_left else _put_center
        x_arg     = lb_x + ib_mg if use_left else box_cx

        # 라인명 (다크그레이, light, 작게)
        sz_ln = _fsize(base, 0.032, 10)
        f_ln  = _font("light", sz_ln)
        iy = put_txt(draw, _wrap(product_name_en.upper(), f_ln, ib_w, draw),
                     x_arg, iy, f_ln, ATOMY_DARK_GRAY, int(sz_ln * 1.3))
        iy += int(GAP * 0.4)

        # 영문 품목명 (헤어바디: 컨셉컬러 / 뷰티: 컨셉컬러 — 크게)
        sz_en = _fsize(base, 0.072, 20)
        f_en  = _font("medium", sz_en)
        en_lines = _smart_split_en(product_name_en, f_en, ib_w, draw)
        iy = put_txt(draw, en_lines, x_arg, iy, f_en, concept, int(sz_en * 1.2))

        # 가로 구분선 (30%)
        en_max_w = max(draw.textbbox((0, 0), ln, font=f_en)[2] for ln in en_lines)
        line_start = (box_cx - en_max_w // 2) if not is_hair else lb_x + ib_mg
        iy += int(GAP * 0.3)
        draw.line([(line_start, iy), (line_start + int(en_max_w * 0.35), iy)],
                  fill=ATOMY_DARK_GRAY, width=1)
        iy += int(GAP * 0.4)

        # 국문 제품명 (헤어바디: 컨셉컬러 / 뷰티: sub_color)
        ko_color = concept if is_hair else sub_color
        sz_ko = _fsize(base, 0.048, 14)
        f_ko  = _font("medium", sz_ko)
        iy = put_txt(draw, _smart_split_ko(product_name_ko, f_ko, ib_w, draw),
                     x_arg, iy, f_ko, ko_color, int(sz_ko * 1.22))
        iy += int(GAP * 0.5)

        # 카피
        sz_cp = _fsize(base, 0.054, 14)
        f_cp  = _font("light", sz_cp)
        iy = put_txt(draw, _wrap(copy_text, f_cp, ib_w, draw),
                     x_arg, iy, f_cp, ATOMY_DARK_GRAY, int(sz_cp * 1.3))

        if functional_desc:
            sz_fn = _fsize(base, 0.026, 8)
            f_fn  = _font("light", sz_fn)
            iy += int(GAP * 0.3)
            put_txt(draw, _wrap(functional_desc, f_fn, ib_w, draw),
                    x_arg, iy, f_fn, ATOMY_LIGHT_GRAY, int(sz_fn * 1.4))

    # ═══════════════════════════════════════════════════════════════
    # 스탠다드·색조 용기·파우치 — 로고 소형 + 세로 텍스트 + 세로 구분선
    # 가이드 p.13·15·17·19·21
    # ═══════════════════════════════════════════════════════════════
    else:
        # 텍스트 정렬:
        # 헤어바디-스탠다드·에센스·옴므 = 좌측 (의무)
        # 헤어바디-앱솔루트 + 뷰티 전체 = 가운데
        use_left_v = is_hair and not is_abs
        # 라인명 (다크그레이, light, 작게)
        sz_ln = _fsize(base, 0.030, 9)
        f_ln  = _font("light", sz_ln)
        if use_left_v:
            y = _put_left(draw, [product_name_en.upper().split(" ")[0]], MG, y, f_ln,
                          ATOMY_DARK_GRAY, int(sz_ln * 1.3))
        else:
            y = _put_center(draw, [product_name_en.upper().split(" ")[0]], CX, y, f_ln,
                            ATOMY_DARK_GRAY, int(sz_ln * 1.3))
        y += int(GAP * 0.3)

        # 세로 구분선 (헤어바디만 적용)
        line_x = MG + int(TEXT_W * 0.12)

        # 영문 품목명 (컨셉컬러)
        sz_en = _fsize(base, 0.060, 16)
        f_en  = _font("medium", sz_en)
        text_x = line_x + int(GAP * 0.5) if use_left_v else MG
        text_w = (TEXT_W - line_x + MG - int(GAP * 0.5)) if use_left_v else TEXT_W
        en_lines = _smart_split_en(product_name_en, f_en, text_w, draw)
        y_en = y
        if use_left_v:
            y_en = _put_left(draw, en_lines, text_x, y_en, f_en, concept, int(sz_en * 1.2))
        else:
            y_en = _put_center(draw, en_lines, CX, y_en, f_en, concept, int(sz_en * 1.2))

        # 가로 구분선 (영문 30%)
        en_max_w = max(draw.textbbox((0, 0), ln, font=f_en)[2] for ln in en_lines)
        ln_start = text_x if use_left_v else CX - en_max_w // 2
        draw.line([(ln_start, y_en + 2), (ln_start + int(en_max_w * 0.35), y_en + 2)],
                  fill=ATOMY_DARK_GRAY, width=1)
        y_en += int(GAP * 0.6)

        # 국문 (헤어바디-스탠다드 등: 컨셉컬러+좌측 / 헤어바디-앱솔루트·뷰티: 가운데)
        ko_clr = concept if is_hair else sub_color
        sz_ko = _fsize(base, 0.040, 12)
        f_ko  = _font("medium", sz_ko)
        if use_left_v:
            y_en = _put_left(draw, _smart_split_ko(product_name_ko, f_ko, text_w, draw),
                             text_x, y_en, f_ko, ko_clr, int(sz_ko * 1.2))
        else:
            y_en = _put_center(draw, _smart_split_ko(product_name_ko, f_ko, text_w, draw),
                               CX, y_en, f_ko, ko_clr, int(sz_ko * 1.2))
        y_en += int(GAP * 0.4)

        # 카피
        sz_cp = _fsize(base, 0.054, 14)
        f_cp  = _font("light", sz_cp)
        if use_left_v:
            y_en = _put_left(draw, _wrap(copy_text, f_cp, text_w, draw),
                             text_x, y_en, f_cp, ATOMY_DARK_GRAY, int(sz_cp * 1.3))
        else:
            y_en = _put_center(draw, _wrap(copy_text, f_cp, text_w, draw),
                               CX, y_en, f_cp, ATOMY_DARK_GRAY, int(sz_cp * 1.3))

        # 세로 구분선 (헤어바디-스탠다드 등만)
        if use_left_v:
            line_top    = y - int(GAP * 0.1)
            line_bottom = y_en
            if line_bottom > line_top:
                draw.line([(line_x, line_top), (line_x, line_bottom)],
                          fill=ATOMY_DARK_GRAY, width=1)
        y = y_en

    # ── 컨셉 이미지 ─────────────────────────────────────────────
    if product_image_bytes and is_container:
        sz_amt_est  = _fsize(base, 0.022, 8)
        img_bottom  = H - int(MG * 0.4) - sz_amt_est * 3
        img_zone_h  = max(60, img_bottom - y - int(GAP * 0.3))
        p = _fit_image(product_image_bytes, int(W * 0.55), img_zone_h)
        if p and y + p.height <= img_bottom:
            _paste(img, p, W - p.width - MG, y + int(GAP * 0.3))

    buf = io.BytesIO()
    img.save(buf, format="PNG", dpi=(150, 150))
    buf.seek(0)
    return buf.getvalue()


# ─── 퍼블릭 API ──────────────────────────────────────────────────


def generate_design(
    category: str,
    packaging_type: str,
    product_name_ko: str,
    product_name_en: str,
    copy_text: str,
    concept_color: str,
    content_amount: str,
    functional_desc: str = "",
    product_image_bytes: Optional[bytes] = None,
    width_mm: float = 100.0,
    height_mm: float = 150.0,
) -> bytes:
    """실제 제품 치수(mm)를 기반으로 가이드 레이아웃 디자인을 생성한다."""
    W, H = _canvas_size(width_mm, height_mm)
    concept = _rgb(concept_color)
    kwargs = dict(
        W=W, H=H,
        product_name_ko=product_name_ko,
        product_name_en=product_name_en,
        copy_text=copy_text,
        concept=concept,
        content_amount=content_amount,
        functional_desc=functional_desc,
        product_image_bytes=product_image_bytes,
        category=category,
    )
    is_beauty = any(k in category for k in ("뷰티", "색조", "헤어", "옴므"))
    if is_beauty:
        return _beauty_render(**kwargs, packaging_type=packaging_type)
    if W > H:
        return _landscape(**kwargs)
    return _portrait(**kwargs)
