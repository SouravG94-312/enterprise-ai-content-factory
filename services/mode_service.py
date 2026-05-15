from typing import Any, Dict

MODE_CONFIGS: Dict[str, Dict[str, Any]] = {
    "fast_shorts": {
        "description": "Fast daily short-form workflow with only the essentials.",
        "research_depth": "compact",
        "script_word_range": "90-130",
        "visual_depth": "simple",
        "linkedin_depth": "short_post",
        "calendar_depth": "minimal",
        "thumbnail_depth": "minimal",
        "include_deep_repurposing": False,
        "output_priority": ["final_script", "visuals", "image_prompts", "thumbnail", "linkedin"]
    },
    "premium_shorts": {
        "description": "High-quality short-form workflow with script, visuals, LinkedIn, thumbnail, and calendar guidance.",
        "research_depth": "focused",
        "script_word_range": "110-150",
        "visual_depth": "practical_sequence",
        "linkedin_depth": "full_post_carousel",
        "calendar_depth": "repurposing_plan",
        "thumbnail_depth": "professional",
        "include_deep_repurposing": True,
        "output_priority": ["research", "insights", "final_script", "visuals", "image_prompts", "linkedin", "thumbnail", "calendar"]
    },
    "long_form": {
        "description": "Detailed long-form YouTube workflow with structure, examples, section flow, visuals, and repurposing.",
        "research_depth": "deep",
        "script_word_range": "duration_based",
        "visual_depth": "detailed",
        "linkedin_depth": "article_and_post",
        "calendar_depth": "series_plan",
        "thumbnail_depth": "professional_variants",
        "include_deep_repurposing": True,
        "output_priority": ["research", "insights", "final_script", "visuals", "image_prompts", "linkedin", "thumbnail", "calendar"]
    },
    "thought_leadership": {
        "description": "Consulting-style thought leadership workflow optimized for LinkedIn, carousel, and strategic content assets.",
        "research_depth": "consulting",
        "script_word_range": "content_type_based",
        "visual_depth": "simple",
        "linkedin_depth": "premium_carousel",
        "calendar_depth": "campaign_plan",
        "thumbnail_depth": "optional",
        "include_deep_repurposing": True,
        "output_priority": ["research", "insights", "linkedin", "final_script", "image_prompts", "calendar"]
    }
}


def resolve_output_mode(requested_mode: str | None, content_type: str) -> str:
    if requested_mode and requested_mode in MODE_CONFIGS:
        return requested_mode
    if content_type == "long_form_youtube":
        return "long_form"
    return "premium_shorts"


def get_mode_settings(mode: str) -> Dict[str, Any]:
    return MODE_CONFIGS.get(mode, MODE_CONFIGS["premium_shorts"])
