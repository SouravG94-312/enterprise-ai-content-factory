"""Central prompt registry.

Keep prompt selection/versioning in one place so prompt upgrades are controlled
without changing agent orchestration code.
"""
from prompts.research_prompt import RESEARCH_PROMPT
from prompts.insight_prompt import INSIGHT_PROMPT
from prompts.script_prompt import SCRIPT_PROMPT
from prompts.storytelling_humanizer_prompt import STORYTELLING_HUMANIZER_PROMPT
from prompts.script_review_prompt import SCRIPT_REVIEW_PROMPT
from prompts.final_script_prompt import FINAL_SCRIPT_PROMPT
from prompts.visual_prompt import VISUAL_PROMPT
from prompts.image_prompt_prompt import IMAGE_PROMPT_PROMPT
from prompts.linkedin_prompt import LINKEDIN_PROMPT
from prompts.thumbnail_prompt import THUMBNAIL_PROMPT
from prompts.calendar_prompt import CALENDAR_PROMPT

PROMPT_REGISTRY = {
    "research:v2.2": RESEARCH_PROMPT,
    "insight:v2.2": INSIGHT_PROMPT,
    "script:v2.2": SCRIPT_PROMPT,
    "storytelling_humanizer:v2.2": STORYTELLING_HUMANIZER_PROMPT,
    "script_review:v2.2": SCRIPT_REVIEW_PROMPT,
    "final_script:v2.2": FINAL_SCRIPT_PROMPT,
    "visual:v2.2": VISUAL_PROMPT,
    "image_prompt:v2.2": IMAGE_PROMPT_PROMPT,
    "linkedin:v2.2": LINKEDIN_PROMPT,
    "thumbnail:v2.2": THUMBNAIL_PROMPT,
    "calendar:v2.2": CALENDAR_PROMPT,
}

DEFAULT_PROMPT_VERSION = "v2.2"


def get_prompt(name: str, version: str = DEFAULT_PROMPT_VERSION) -> str:
    key = f"{name}:{version}"
    if key not in PROMPT_REGISTRY:
        raise KeyError(f"Prompt not found in registry: {key}")
    return PROMPT_REGISTRY[key]
