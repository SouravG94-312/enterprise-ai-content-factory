import json
from pathlib import Path
from typing import Any, Dict

from services.brand_service import active_brand_profile

VISUAL_BRAND_MEMORY_PATH = Path("brand") / "visual_brand.json"
LEGACY_VISUAL_BRAND_MEMORY_PATH = Path("config") / "visual_brand_memory.json"


def load_visual_brand_memory() -> Dict[str, Any]:
    """Load visual brand memory from DB profile payload, then JSON seed files."""
    profile = active_brand_profile()
    if profile and profile.profile_payload:
        visual_brand = profile.profile_payload.get("visual_brand")
        if isinstance(visual_brand, dict) and visual_brand:
            return visual_brand
    return fallback_visual_brand_memory()


def fallback_visual_brand_memory() -> Dict[str, Any]:
    for path in [VISUAL_BRAND_MEMORY_PATH, LEGACY_VISUAL_BRAND_MEMORY_PATH]:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    return {
        "visual_identity": "Enterprise cinematic consulting aesthetic",
        "primary_colors": ["deep navy", "teal", "white", "dark gray"],
        "style_keywords": ["clean", "minimal", "premium", "executive"],
        "avoid": ["cartoon", "anime", "cyberpunk overload", "cheap stock photo look"],
        "default_aspect_ratios": {"youtube_shorts": "9:16", "long_form_youtube": "16:9"},
    }
