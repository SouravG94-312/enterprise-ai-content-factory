from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ContentRequest(BaseModel):
    topic: str = Field(..., min_length=3)
    duration: str = Field(..., description="Example: '60 seconds', '8 minutes'")
    content_type: str = Field(..., description="youtube_shorts or long_form_youtube")
    audience: Optional[str] = "Enterprise professionals, AI architects, managers, consultants, CIO aspirants"
    tone: Optional[str] = "Smart, practical, executive, calm authority, not hype-driven"
    creator_positioning: Optional[str] = "Enterprise AI Insider"
    include_calendar: bool = True
    include_thumbnail: bool = True
    include_image_prompts: bool = True
    output_mode: str | None = Field(default=None, description="fast_shorts, premium_shorts, long_form, or thought_leadership")


class ContentState(BaseModel):
    topic_id: str
    topic: str
    duration: str
    content_type: str
    audience: str
    tone: str
    creator_positioning: str
    include_calendar: bool = True
    include_thumbnail: bool = True
    include_image_prompts: bool = True
    output_mode: str | None = Field(default=None, description="fast_shorts, premium_shorts, long_form, or thought_leadership")

    research: Dict[str, Any] = Field(default_factory=dict)
    insights: Dict[str, Any] = Field(default_factory=dict)
    draft_script: Dict[str, Any] = Field(default_factory=dict)
    humanized_script: Dict[str, Any] = Field(default_factory=dict)
    script_review: Dict[str, Any] = Field(default_factory=dict)
    final_script: Dict[str, Any] = Field(default_factory=dict)
    visuals: Dict[str, Any] = Field(default_factory=dict)
    image_prompts: Dict[str, Any] = Field(default_factory=dict)
    visual_brand_memory: Dict[str, Any] = Field(default_factory=dict)
    linkedin: Dict[str, Any] = Field(default_factory=dict)
    thumbnail: Dict[str, Any] = Field(default_factory=dict)
    calendar: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
