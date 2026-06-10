"""디자인 가이드 JSON 로더."""
import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def load_design_guide() -> dict:
    """디자인 가이드를 로드한다. 최초 1회만 파일을 읽고 이후 캐시를 반환한다."""
    guide_path = Path(__file__).parent.parent / "data" / "design_guide.json"
    with open(guide_path, "r", encoding="utf-8") as f:
        return json.load(f)
