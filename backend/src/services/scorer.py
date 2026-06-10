"""Gemini Vision API를 이용한 디자인 채점 서비스."""
import asyncio
import io
import json
import os
import time

import google.generativeai as genai
from PIL import Image

from src.config.constants import API_TIMEOUT_SEC, MAX_RETRIES, RETRY_DELAY_SEC, SCORE_PASS_THRESHOLD, SCORE_REVIEW_THRESHOLD
from src.services.guide_loader import load_design_guide


def _build_packaging_rules_text(guide: dict, packaging_type: str) -> str:
    """용기 종류별 전용 규칙 텍스트를 생성한다."""
    pkg = guide.get("packaging_type_rules", {}).get(packaging_type)
    if not pkg:
        return ""
    lines = [f"\n## 용기 종류: {packaging_type} — 전용 규칙"]
    for rule in pkg.get("key_rules", []):
        lines.append(f"- {rule}")
    return "\n".join(lines)


def _build_category_rules_text(guide: dict, category: str) -> str:
    """카테고리별 전용 규칙 텍스트를 생성한다."""
    cat = guide["category_rules"].get(category, {})
    if not cat.get("guide_available", False):
        note = cat.get("note", "별도 가이드 없음")
        return f"\n⚠️ [{category}] {note} 아래 일반 가이드 기준으로 채점합니다."

    lines = [f"\n## {category} 카테고리 전용 규칙"]

    # 제품명 크기 관계 (카테고리별로 다름 — 반드시 명시)
    pn = cat.get("product_name", {}) or cat.get("standard_line", {}).get("product_name", {})
    if pn.get("size_relationship_rule"):
        lines.append(f"- 【제품명 크기 규칙】 {pn['size_relationship_rule']}")
        lines.append(f"  가이드 수치: {pn.get('size_relationship', '')}")
    if "color_line" in cat and "note" in cat["color_line"]:
        lines.append(f"- 【옴므 색조 주의】 {cat['color_line']['note']}")
        lines.append(f"  용기: {cat['color_line'].get('container', {}).get('print_color', '')}")
        lines.append(f"  단박스: {cat['color_line'].get('box', {}).get('main_color', '')}")

    if "product_type_rules" in cat:
        ptr = cat["product_type_rules"]
        lines.append("- 【제품 형태별 규칙】")
        for ptype, prules in ptr.items():
            lines.append(f"  · {ptype}: {prules.get('note', '')} / 심볼 {prules.get('atomy_symbol_scale','')}")
    if "bi_logo" in cat:
        b = cat["bi_logo"]
        lines.append(f"- BI 로고: {b.get('color','')}, {b.get('scale','')}")
    if "atomy_symbol" in cat:
        s = cat["atomy_symbol"]
        lines.append(f"- 애터미 심볼: {s.get('color','')}, {s.get('scale','')}")
    if "color_box_ratio" in cat:
        lines.append(f"- 컬러박스 비율: {cat['color_box_ratio']}")
    if "color_box_color" in cat:
        lines.append(f"- 컬러박스 색상: {cat['color_box_color']}")
    if "line_box" in cat:
        lb = cat["line_box"]
        lines.append(f"- Line Box: {lb.get('color','')}, stroke {lb.get('stroke_pt','')}, {lb.get('scale', lb.get('note',''))}")
    if "sub_color" in cat:
        lines.append(f"- 서브 컬러: {cat['sub_color']}")
    if "main_image_scale" in cat:
        lines.append(f"- 메인이미지: {cat['main_image_scale']}")
    if "legal_requirements" in cat:
        for req in cat["legal_requirements"]:
            lines.append(f"- 법규 요건: {req}")
    if "layout" in cat:
        lay = cat["layout"]
        if "spacing" in lay:
            lines.append(f"- 여백 규칙: {lay['spacing']}")

    return "\n".join(lines)


def _build_scoring_prompt(guide: dict, category: str, is_export: bool, packaging_type: str = "", language: str = "ko") -> str:
    """채점 기준을 담은 프롬프트를 생성한다."""
    # 제품명 표기 규칙 (수출 여부에 따라 분기)
    if is_export:
        primary_language_rule = "수출 대상국 현지 언어 제품명이 영문 제품명보다 크게 표기되어야 함 (수출용 제품 기준)"
    else:
        primary_language_rule = "국문 제품명이 영문 제품명보다 크게 표기되어야 함 (국문 우선 원칙)"

    criteria_lines = []
    for item in guide["scoring_criteria"]:
        name_field = item.get("name_en", item["name"]) if language == "en" else item["name"]
        score_label = f"max {item['max_score']} pts" if language == "en" else f"최대 {item['max_score']}점"
        criteria_lines.append(f"\n### {name_field} ({score_label})")
        criteria_lines.append(f"{'Objective' if language == 'en' else '평가 목적'}: {item['description']}")
        for check in item["checklist"]:
            if "주요 언어" in check and "제품명" in check:
                criteria_lines.append(f"- {check} → {primary_language_rule}")
            else:
                criteria_lines.append(f"- {check}")

    criteria_text = "\n".join(criteria_lines)

    color_text = ""
    for c in guide["color_system"]["main_colors"]:
        color_text += f"\n- {c['name']}: {c['hex']} (RGB: {c['rgb']['r']},{c['rgb']['g']},{c['rgb']['b']})"

    category_rules_text = _build_category_rules_text(guide, category)
    packaging_rules_text = _build_packaging_rules_text(guide, packaging_type) if packaging_type else ""

    items_example = ""
    for i, item in enumerate(guide["scoring_criteria"]):
        items_example += f"""
    {{
      "id": "{item['id']}",
      "name_ko": "{item['name']}",
      "name_en": "{item.get('name_en', item['name'])}",
      "score": <integer 0~{item['max_score']}>,
      "max_score": {item['max_score']},
      "feedback_ko": "<한국어 피드백 1~2문장>",
      "feedback_en": "<English feedback 1-2 sentences>"
    }}{"," if i < len(guide["scoring_criteria"]) - 1 else ""}"""

    lang_instruction = (
        "Always provide BOTH Korean and English feedback/summary. "
        "feedback_ko and summary_ko must be written in Korean. "
        "feedback_en and summary_en must be written in English. "
        "Both versions must convey the same evaluation content."
    )
    if language == "en":
        export_note = "✈️ Export Product" if is_export else "🇰🇷 Domestic Product"
    else:
        export_note = "✈️ 수출용 제품" if is_export else "🇰🇷 국내용 제품"
    packaging_note = f" / 용기 종류: {packaging_type}" if packaging_type else ""

    return f"""당신은 애터미(Atomy) 패키지 디자인 가이드 준수 여부를 채점하는 전문 심사자입니다.

## ⚠️ 최우선 원칙 — 반드시 숙지하세요

**선택된 카테고리: {category} / 용기 종류: {packaging_type or "미선택"}**

이 채점에서 유일한 기준은 위에 선택된 카테고리와 용기 종류입니다.
절대로 다음을 하지 마세요:
- 이미지를 보고 "실제로는 다른 카테고리 제품인 것 같다"고 추론하여 다른 카테고리 기준을 적용하는 것
- "이 제품은 뷰티 카테고리처럼 보이므로 뷰티 기준을 적용했다"는 식의 판단
- 선택된 카테고리 외의 기준을 참고하거나 면책사유로 사용하는 것

예시: 제출자가 '헤어바디-스탠다드'를 선택했다면, 이미지가 뷰티 제품처럼 보여도 반드시 헤어바디-스탠다드 기준으로만 채점합니다. 이미지의 실제 카테고리를 추정하여 점수를 올려주거나 내려주지 마세요.

제출된 패키지 디자인 이미지를 아래 채점 기준에 따라 엄격하게 평가해주세요.

## 제출 정보
- 제품 카테고리: {category}
- 제품 구분: {export_note}{packaging_note}

## 애터미 브랜드 메인 컬러 참고
{color_text}
{category_rules_text}
{packaging_rules_text}

## ⚠️ 채점 전 사전 강제 체크 (이 항목은 채점보다 먼저 수행하세요)

### [뷰티 카테고리 로고 일치 여부 — 최우선 규칙]
채점 시작 전, 이미지에서 다음을 반드시 확인하세요:

**STEP 1: 이미지에 "ABSOLUTE" 텍스트가 있는지 눈으로 직접 확인하세요.**
- "ABSOLUTE" 글자가 이미지 어디든 보이면 → 이 제품은 앱솔루트 라인입니다.
- "ABSOLUTE" 글자가 전혀 없으면 → 이 제품은 스탠다드 라인입니다.

**STEP 2: 선택된 카테고리와 대조합니다.**
- 이미지에 "ABSOLUTE" 있음 + 선택 카테고리 = "뷰티-스탠다드" → **로고 및 심볼 항목: 강제 0점. 이유: 카테고리 불일치 (앱솔루트 로고를 스탠다드로 제출)**
- 이미지에 "ABSOLUTE" 없음 + 선택 카테고리 = "뷰티-앱솔루트" → **로고 및 심볼 항목: 강제 0점. 이유: 카테고리 불일치**
- 일치하면 정상 채점 진행

이 규칙은 다른 모든 항목보다 우선합니다. 로고가 예쁘게 배치되어 있어도, 카테고리 불일치면 로고 항목은 반드시 0점입니다.

---

## 채점 기준 (총 100점)
{criteria_text}

## 채점 시 핵심 측정 포인트 (반드시 확인)

### [컬러박스 비율] — "컬러박스 / Line Box 비율" 항목 채점 시
- 이미지에서 컬러박스(하단 컬러 구역)의 세로 높이를 패키지 전체 세로 높이와 비교
- 컬러박스가 전체 세로의 약 25%(1/4)인지 33%(1/3)인지 시각적으로 추정
- 건강기능식품(가로형 중): 1/3 기준 / 건강기능식품(세로형 소): 1/4 기준
- 식품(소): 1/4 기준 / 식품(대): 1/3 기준
- 컬러박스가 너무 크거나(40% 이상) 너무 작으면(15% 이하) 대폭 감점
- 컬러박스가 아예 없으면 해당 항목 0점

### [제품명 텍스트 비율] — "제품명 텍스트 비율 및 타이포그래피" 항목 채점 시
- 위 카테고리 전용 규칙의 【제품명 크기 규칙】을 기준으로 국문/영문 크기 관계를 평가한다
- 카테고리마다 규칙이 다름: 건강기능식품·식품은 국문 > 영문 / 헤어바디·뷰티는 영문 ≥ 국문
- 규칙과 반대 방향으로 표기되어 있으면 감점 (예: 헤어바디인데 국문이 영문보다 크면 감점)
- 라인명 → 제품명 → 카피 순으로 폰트 크기 위계가 시각적으로 구분되는지 확인
- 텍스트에 stroke(외곽선)가 적용되어 선명하게 보이는지 확인

### [좌측/가운데 정렬 판별 방법 — 헤어바디-스탠다드·헤어에센스·옴므 전용 필수 체크]
이 카테고리들은 제품명·카피가 반드시 좌측 정렬이어야 합니다. 아래 시각적 기준으로 판단하세요.

**좌측 정렬 특징 (정상)**:
- 모든 텍스트 줄의 시작점(왼쪽 끝)이 일직선으로 정렬됨
- 긴 줄과 짧은 줄 모두 왼쪽에서 시작하여, 오른쪽 끝은 줄마다 다름 (들쭉날쭉)
- 마치 글이 왼쪽 벽에 붙어있는 형태

**가운데 정렬 특징 (위반)**:
- 각 줄이 수평 중앙을 기준으로 양쪽 대칭
- 짧은 줄일수록 양쪽에 여백이 생겨 들여쓰기처럼 보임
- 여러 줄이 있을 때 피라미드형 또는 마름모형으로 보임
- 텍스트 블록의 왼쪽 끝이 줄마다 다름

**판정 방법 — 단계별로 반드시 수행하세요**:

STEP 1. 용기/라벨의 수평 중심선을 머릿속으로 그으세요 (용기 가장 왼쪽과 가장 오른쪽의 중간점).

STEP 2. 각 텍스트 줄의 왼쪽 여백과 오른쪽 여백을 비교하세요:
  - 왼쪽 여백 ≈ 오른쪽 여백 → **가운데 정렬** (이미지에서 텍스트가 중심에 위치)
  - 왼쪽 여백 << 오른쪽 여백 (텍스트가 왼쪽에 치우침) → **좌측 정렬**

STEP 3. 로고의 위치도 확인:
  - 로고가 용기 중앙에 있으면: 텍스트도 중앙일 가능성 높음
  - 텍스트가 로고 왼쪽 끝과 정확히 같은 x좌표에서 시작하면 좌측 정렬

STEP 4. 판정 기준:
  - 2줄 이상일 때 각 줄의 왼쪽 시작점이 **다르면** → 가운데 정렬
  - 2줄 이상일 때 각 줄의 왼쪽 시작점이 **같으면** → 좌측 정렬
  - 텍스트 블록이 용기 가운데를 기준으로 **대칭**으로 보이면 → 가운데 정렬

★ 실전 예시:
  - "FOAM CLEANSER" (짧음) / "Acne Cleansing Care" (긺) 두 줄의 왼쪽 시작이 다름 → **가운데 정렬**
  - "FOAM CLEANSER" / "Acne Cleansing Care" 두 줄의 왼쪽 시작이 같음 → **좌측 정렬**

**규칙**: 헤어바디-스탠다드·헤어에센스·옴므에서 가운데 정렬이 확인되면 → 레이아웃 항목 0점

### [장평·자간·줄간격 판별] — "제품명 텍스트 비율 및 타이포그래피" 항목 채점 시
- 글자 가로폭이 세로 대비 과도하게 좁거나(장평 80% 미만) 넓은(120% 초과) 경우 감점 — 글자가 찌그러지거나 늘어나 보이면 위반
- 자간이 너무 좁아 인접한 글자끼리 겹쳐 보이거나 붙어 판독이 어려운 경우 감점
- 줄간격(행간)이 너무 좁아 위아래 텍스트가 겹치거나 시각적으로 답답해 보이는 경우 감점
- 특히 좁은 용기나 단박스에서 텍스트를 강제로 압축한 흔적이 보이면 감점

### [폰트 판별] — "제품명 텍스트 비율 및 타이포그래피" 항목 채점 시
- 국문·영문 제품명과 카피에 사용된 폰트가 고딕 계열 산세리프인지 시각적으로 판단
- 애터미 M/L 폰트는 획이 균일한 고딕 계열 산세리프 — 세리프(삐침 있음), 손글씨체, 장식체면 위반
- DINOT 계열도 기하학적 산세리프이므로 허용
- 수출국 현지 언어(중국어·일본어·아랍어 등)는 해당 언어 전용 폰트 사용 허용 — 단, 폰트 일관성(같은 폰트 패밀리 내 굵기 변화)은 유지해야 함
- 폰트 판별이 이미지에서 불확실한 경우 "폰트 확인 불가 — 디자인 원본 파일 확인 필요"로 표기하고 부분 점수 부여

### [레이아웃 여백] — "레이아웃 여백 및 구성 균형" 항목 채점 시
- 상·하·좌·우 여백이 눈에 띄게 균일한지 확인
- 텍스트나 이미지가 엣지에 너무 붙어있거나 한쪽으로 쏠려있으면 감점

## 주의사항
- 이미지에서 명확히 보이지 않는 요소는 해당 항목 점수를 0점으로 처리하고 피드백에 "확인 불가"로 표기
- 부분적으로 보이는 요소는 부분 점수 부여 가능
- 모든 피드백은 반드시 한국어로 작성
- 점수는 각 항목 최대점 초과 불가
- 피드백에는 구체적인 관찰 결과를 포함 (예: "컬러박스가 전체의 약 40%로 기준(33%)보다 넓습니다", "국문이 영문보다 약 2배 크게 표기되어 가이드를 준수합니다")
- [뷰티·헤어바디 전면/후면 구성 — 매우 중요]
  뷰티 용기는 전면(前面)과 후면(後面) 구성이 완전히 다릅니다. 채점 이미지는 전면 기준입니다.

  【전면 BI 로고 식별 및 카테고리 일치 확인 — 필수 체크】
  ★ 두 로고의 정확한 시각적 특징을 파악하고 카테고리 일치 여부를 판단하세요.
  ★ 카테고리와 로고가 불일치하면 로고 항목 0점 처리합니다.

  【로고 식별 방법】
  · 앱솔루트 로고: "A T O M Y" + "ABSOLUTE" 텍스트 함께 있음. 색상은 갈색·구리빛·베이지(금박, 사진에서 흰색·크림으로도 보임). 얇은 폰트. 테두리 장식 있을 수 있음.
    ★ 뷰티-앱솔루트인데 "ABSOLUTE" 없이 "ATOMY"만 보이면 → 로고 0점 (절대 만점 불가)
    ★ 뷰티-앱솔루트인데 atomy美 원형 심볼이 전면에 보이면 → 로고 0점 (심볼은 후면 전용)
  · 스탠다드 로고: "A T O M Y" 텍스트 또는 atomy美 심볼 중 하나. 색상 규칙:
    - 흰색·밝은색 용기 → 애터미 블루(#00B5EF) 로고
    - 컬러·어두운색 용기 → 흰색 로고
    - 블루·화이트 외 다른 색상 → 본사 디자인팀 확인 필요 (피드백에 명시)
  · 색조 로고: adelica 로고 또는 ATOMY 로고 사용. 컨셉컬러 적용 (팩트는 은박).
    ★ "ABSOLUTE" 글자가 보이면 → 로고 0점 + 전체 불합격
  · 가장 확실한 구분법: 이미지에 "ABSOLUTE" 글자가 보이면 앱솔루트 로고, 없으면 스탠다드 로고.

  【카테고리 일치 규칙】
  · 뷰티-앱솔루트 / 헤어바디-앱솔루트 카테고리:
    → 반드시 "ATOMY ABSOLUTE" 로고가 전면에 있어야 합격
    → "ATOMY" 텍스트만 있고 "ABSOLUTE" 없으면 → 로고 항목 0점 + 전체 불합격
    → atomy美 원형 심볼이 전면에 보이면 → 로고 항목 0점 + 전체 불합격 (심볼은 후면 전용)
    → ATOMY ABSOLUTE 로고가 있으면 만점 (사진에서 갈색·크림·흰색으로 보여도 금박으로 인정)
  · 뷰티-스탠다드 / 헤어바디-스탠다드 / 헤어에센스 카테고리:
    → 전면에 "ATOMY" 텍스트 로고 또는 atomy美 심볼 중 하나가 있으면 정상 (둘 다 허용)
    → "ABSOLUTE" 글자가 보이면 → 로고 항목 0점 + 전체 불합격 (카테고리 불일치)
    → 로고 색상: 흰색·밝은 용기→블루 또는 다크그레이, 컬러 용기→흰색. 그 외→감점 + "본사 디자인팀 확인 필요" 명시
  · 뷰티-색조 / 옴므 카테고리:
    → 전면 BI 로고: adelica 로고 또는 ATOMY 로고 사용. 컨셉컬러 적용 (팩트는 은박, 옴므 색조는 Pantone 2728C)
    → "ABSOLUTE" 글자가 보이면 → 로고 항목 0점 + 전체 불합격
    → atomy美 심볼은 후면 전용 (Stick 후면은 70% 이상 적용)

  【전면 구성 — 공통 채점 기준】
  · 뷰티 전면에는 atomy美 원형 심볼이 없는 것이 가이드 정상 — 심볼 없다고 절대 감점하지 마세요
  · 뷰티-앱솔루트 전면: BI(ATOMY ABSOLUTE, 금박) + 라인명 + 영문품목명 + 카피 + 내용량
  · 뷰티-스탠다드 전면: BI(ATOMY 로고, 흰 용기=블루/컬러 용기=흰색) + 영문품목명 + 구분선 + 카피 + 내용량
  · 뷰티-스탠다드 로고 색상 평가: 흰색 용기에 블루 로고 → 정상. 컬러 용기에 흰색 로고 → 정상. 그 외 색상 → 감점 + 피드백에 "본사 디자인팀 확인 필요" 명시

  【텍스트 정렬 규칙 — 뷰티/헤어바디 전면 기준】
  · 뷰티 (앱솔루트·스탠다드·색조): 로고 가운데 정렬 + 제품명·카피 가운데 정렬이 정상
    → 텍스트가 좌측 치우쳐 있으면 감점
  · 헤어바디-앱솔루트: 로고 가운데 정렬 + 제품명·카피 가운데 정렬 모두 허용 (유일하게 가운데 허용)
  · 헤어바디-스탠다드·헤어에센스·옴므: 로고 가운데 정렬 + 제품명·카피 반드시 좌측 정렬
    → 텍스트(제품명·카피)가 가운데 정렬이면 → 레이아웃 항목 0점 → 전체 불합격 처리
    → 좌측 정렬이 의무이며 예외 없음. 이미지가 다른 카테고리처럼 보여도 선택 카테고리 기준 적용
  · 헤어바디 제품명 색상: 컨셉컬러 사용이 정상

  【후면 구성 — 채점 이미지가 후면이면】
  · atomy美 심볼(블루 원형) + 국/영문 제품명 + 표시사항(성분·제조사 등) + 분리배출마크
  · 후면 이미지에는 BI 텍스트 로고(ATOMY ABSOLUTE 또는 ATOMY)가 없는 것이 정상
- [금박 인쇄 규칙] 금박(gold foil) 인쇄는 사진·이미지에서 흰색, 크림색, 베이지색, 밝은 회색으로 보일 수 있습니다. 사진의 반사·조명 때문입니다. 색상이 실제 금색이 아니더라도 금박 처리로 판단하세요. 뷰티-앱솔루트 제품의 BI 로고(ATOMY ABSOLUTE)가 흰색으로 보여도 금박으로 처리한 것이므로 감점하지 마세요.
- [용기·파우치 규칙 — 매우 중요] 용기(병·튜브·자·파우치) 타입에는 컬러박스가 없습니다. 이것은 가이드 위반이 아닙니다(가이드 p.9·11·13·15·17·19·21 확인). 용기 타입인데 컬러박스가 없다고 감점하지 마세요. 대신 구분선(가로 0.3pt, 제품명 30%) 적용 여부와 라벨 레이아웃을 평가하세요.
- [사진 품질 규칙] 실제 제품 사진은 조명, 반사, 카메라 각도로 인해 여백이 불균일하게 보이거나 색상이 달라 보일 수 있습니다. 사진 촬영 조건으로 인한 시각적 차이를 디자인 가이드 위반으로 판단하지 마세요. 디자인 자체의 구조와 요소 배치를 평가하세요.
- [인증마크 규칙] 인증마크(GMP·건강기능식품·HACCP 등)는 필수 요소가 아니다. 이미지에 인증마크가 존재하는 경우에만 위치와 레이아웃이 가이드에 맞는지 평가한다. 인증마크가 없으면 해당 체크 항목은 N/A로 처리하고 감점하지 않는다.
- {lang_instruction}
- [폰트 크기 규칙 — 매우 중요] 가이드의 모든 폰트 크기 수치는 "이상(최소값)"이다. 예를 들어 "6pt 이상"은 6pt 또는 그보다 큰 모든 크기가 허용된다는 의미다. 폰트가 가이드 최소값보다 크면 정상이고, 최소값보다 작을 때만 감점한다. 폰트가 가이드 수치보다 크다는 이유로 감점하지 않는다.

## 응답 형식
반드시 아래 JSON 형식으로만 응답하세요 (JSON 외 다른 텍스트 없이):
{{
  "items": [{items_example}
  ],
  "summary_ko": "<전체 평가 요약 2~3문장 (한국어)>",
  "summary_en": "<Overall evaluation summary, 2-3 sentences in English>"
}}"""


def _call_gemini_sync(image_bytes: bytes, prompt: str) -> dict:
    """Gemini Vision API 동기 호출 — MAX_RETRIES 재시도 포함."""
    genai.configure(api_key=os.environ["GEMINI_API_KEY"])
    model = genai.GenerativeModel("gemini-3.1-flash-lite-preview")
    image = Image.open(io.BytesIO(image_bytes))
    last_error: Exception = RuntimeError("알 수 없는 오류")

    for attempt in range(MAX_RETRIES):
        try:
            response = model.generate_content(
                [image, prompt],
                request_options={"timeout": API_TIMEOUT_SEC},
            )
            return _parse_json_response(response.text)
        except Exception as e:
            last_error = e
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY_SEC)

    raise last_error


def _parse_json_response(raw: str) -> dict:
    """Gemini 응답 텍스트에서 JSON을 파싱한다."""
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(text[start:end])
        raise ValueError(f"JSON 파싱 실패: {raw[:200]}")


async def score_design(
    image_bytes: bytes,
    content_type: str,
    category: str,
    is_export: bool,
    packaging_type: str = "",
    language: str = "ko",
) -> dict:
    """패키지 디자인 이미지를 채점하고 결과를 반환한다."""
    guide = load_design_guide()
    prompt = _build_scoring_prompt(guide, category, is_export, packaging_type, language)

    result = await asyncio.to_thread(_call_gemini_sync, image_bytes, prompt)

    total = sum(item.get("score", 0) for item in result.get("items", []))
    score = min(max(int(total), 0), 100)
    result["total_score"] = score

    # 항목별 합격/불합격 판정 (60% 미만이면 해당 항목 불합격)
    ITEM_PASS_RATIO = 0.60
    any_item_fail = False
    for item in result.get("items", []):
        item_score = item.get("score", 0)
        item_max   = item.get("max_score", 1)
        item_ok    = (item_score / item_max) >= ITEM_PASS_RATIO
        item["item_pass"] = item_ok
        if not item_ok:
            any_item_fail = True

    # 하나라도 불합격이면 전체 불합격 (점수 무관)
    if any_item_fail:
        result["tier"] = "fail"
        result["pass"] = False
    else:
        result["tier"] = "pass" if score >= SCORE_PASS_THRESHOLD else ("review" if score >= SCORE_REVIEW_THRESHOLD else "fail")
        result["pass"] = score >= SCORE_PASS_THRESHOLD
    result["category"] = category
    result["is_export"] = is_export
    result["packaging_type"] = packaging_type
    result["language"] = language

    return result
