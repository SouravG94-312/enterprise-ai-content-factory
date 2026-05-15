import json
import os
from typing import Dict, Any
from dotenv import load_dotenv

load_dotenv()

MOCK_LLM = os.getenv("MOCK_LLM", "false").lower() == "true" or not os.getenv("OPENAI_API_KEY")


def _mock_response(prompt: str) -> str:
    lower = prompt.lower()
    if "section modification specialist" in lower:
        data = {
            "hook": "Most teams do not need more AI ideas. They need sharper AI choices.",
            "script": "Most teams do not need more AI ideas. They need sharper AI choices. Start with the workflow, not the tool. Find the decision that repeats often, costs money when it is wrong, and has data close enough to use. Then ask three questions. Who owns the KPI? What is the baseline today? What can improve in 45 days? If you cannot answer those, the use case is not ready. Keep it simple: decision, data, owner, target.",
            "word_count": 82,
            "estimated_duration_seconds": 45,
            "modification_notes": ["Made the language more conversational.", "Shortened for a 45-second target.", "Preserved the business-first constraints."]
        }
    elif "research strategist" in lower:
        data = {
            "enterprise_context": "High-value AI use cases should be selected from measurable business pain points, not from tool excitement.",
            "pain_points": ["unclear ROI", "poor data readiness", "weak executive ownership", "pilot fatigue"],
            "frameworks": ["Value vs Feasibility", "Data Readiness", "Risk & Control", "90-day thin slice"],
            "consulting_angle": "Anchor every AI idea to a KPI, owner, baseline, and measurable outcome.",
            "do_not_invent_metrics": True
        }
    elif "insight extraction" in lower:
        data = {
            "core_angle": "Use case selection should start with business value and data readiness.",
            "three_key_points": ["Anchor to a KPI", "Validate data at the decision point", "Ship a 90-day thin slice"],
            "contrarian_insight": "The best AI use case is often not the most exciting one.",
            "example": "Hypothetical example: instead of a generic chatbot, choose invoice triage if it has clear volume, baseline, and ownership.",
            "recommended_script_direction": "Practical consulting-style framework with one memorable takeaway."
        }
    elif "storytelling humanizer" in lower:
        data = {
            "hook": "Most companies pick AI use cases backwards.",
            "script": "Most companies pick AI use cases backwards. They start with the tool, then search for a problem. In real enterprises, that usually creates random pilots. A better approach is simple: start with a business pain, a measurable KPI, and a workflow where decisions repeat every day. Then check whether the data is available, permitted, and trusted enough to use. What I often see is this: the boring workflow usually creates more value than the exciting demo. So before funding any AI idea, ask three questions. Who owns the KPI? Is the data ready? Can we prove value in 90 days? If not, it is not ready for serious AI investment.",
            "humanized_elements": ["added practical observation", "made language more conversational", "added enterprise nuance"],
            "pause_points": ["after backwards", "after random pilots", "before three questions"],
            "cta": "Follow for practical enterprise AI playbooks.",
            "key_takeaways": ["Start with business pain", "Validate data readiness", "Define a 90-day proof point"],
            "engagement_questions": ["Which AI use case in your backlog has a clear KPI owner?"],
            "word_count": 126,
            "estimated_duration_seconds": 56
        }
    elif "script quality reviewer" in lower:
        data = {
            "score": 8,
            "is_speakable_within_duration": True,
            "issues": ["Keep only one core idea", "Avoid unsupported metrics"],
            "recommended_changes": ["Make the script more conversational", "Label examples as hypothetical"],
            "approval_status": "approved_with_minor_changes"
        }
    elif "final script refiner" in lower or "premium-quality video script" in lower:
        data = {
            "hook": "Most companies pick AI use cases the wrong way.",
            "script": "Most companies pick AI use cases by asking: what can this tool do? That is the wrong question. The better question is: where do we have measurable business pain, repeatable decisions, and available data? Start with one KPI, like cost per ticket, cycle time, uptime, or revenue leakage. Then check three things. Is the process high-volume? Is the decision repeatable? Is the data available at the point of decision? If yes, you may have a strong AI use case. My practical rule is simple: if you cannot define the business owner, baseline metric, and 90-day success target, it is probably not ready for AI investment.",
            "pause_points": ["after hook", "after three things", "before final rule"],
            "cta": "Follow for practical enterprise AI playbooks.",
            "word_count": 124,
            "estimated_duration_seconds": 55
        }
    elif "visual storytelling" in lower or "practical visual suggestion" in lower:
        data = {
            "recording_style": "Talking head with clean captions and simple AI/business overlays.",
            "on_screen_text": ["Start with KPI", "High-volume + repeatable", "Data available?", "90-day success target"],
            "simple_broll": ["dashboard screenshot mockup", "workflow diagram", "scorecard visual"],
            "editing_notes": ["Use jump cuts", "Add captions", "Use 2-3 simple overlays only"],
            "caption_style": "Clean white captions with highlighted keywords."
        }

    elif "visual asset prompt agent" in lower or "image-generation prompts" in lower:
        data = {
            "image_prompt_strategy": "Generate selective consulting-style visuals that support the recorded talking-head video without replacing the creator.",
            "visual_style_guide": {
                "recommended_style": "premium enterprise consulting framework visuals",
                "color_palette": ["deep navy", "teal", "white", "dark gray"],
                "typography_direction": "clean, bold, legible enterprise presentation typography",
                "avoid": ["cartoon", "anime", "cyberpunk overload", "cheap stock photo look", "unreadable text"]
            },
            "visual_assets": [
                {
                    "asset_id": "asset_01",
                    "scene_reference": "Step 2 scorecard / prioritization",
                    "timestamp_or_section": "00:20-00:40",
                    "asset_name": "impact_feasibility_matrix",
                    "asset_type": "framework_visual",
                    "asset_purpose": "Show how to prioritize enterprise AI use cases by impact and feasibility with risk overlay.",
                    "aspect_ratio": "9:16",
                    "generation_prompt": "Professional enterprise consulting style 2x2 matrix for AI use-case prioritization, x-axis labeled Feasibility, y-axis labeled Business Impact, top-right quadrant highlighted in teal and labeled Priority AI Opportunities, subtle risk overlay icon, deep navy background, clean white typography, minimal premium corporate design, modern enterprise AI aesthetic, presentation-grade, high contrast, legible labels, no logos",
                    "negative_prompt": "cartoon, anime, cyberpunk clutter, unreadable text, fake company logos, cheap stock photo, messy layout",
                    "editing_usage_notes": "Use as a 1.5-second overlay during the Impact × Feasibility line.",
                    "animation_suggestion": "Highlight the top-right quadrant with a subtle glow or zoom."
                },
                {
                    "asset_id": "asset_02",
                    "scene_reference": "Step 3 governance gate",
                    "timestamp_or_section": "00:40-00:49",
                    "asset_name": "owner_kpi_baseline_90day_gate",
                    "asset_type": "framework_visual",
                    "asset_purpose": "Show governance gate criteria before funding an AI use case.",
                    "aspect_ratio": "9:16",
                    "generation_prompt": "Clean enterprise AI governance gate visual, four checklist tiles labeled Owner, KPI, Baseline, 90-Day Target, teal checkmarks, navy and white consulting slide aesthetic, simple premium corporate design, legible typography, subtle glassmorphism, no logos",
                    "negative_prompt": "cartoon, neon clutter, unreadable text, excessive icons, low-quality stock style",
                    "editing_usage_notes": "Use behind the speaker or as a full-screen cutaway while saying No owner, no use case.",
                    "animation_suggestion": "Animate each tile appearing one by one."
                }
            ],
            "recommended_generation_order": ["impact_feasibility_matrix", "owner_kpi_baseline_90day_gate"],
            "reuse_notes": "These assets can be reused across AI strategy, use-case prioritization, and consulting workshop videos."
        }
    elif "linkedin" in lower:
        data = {
            "post": "Most companies pick AI use cases backwards. They start with the tool. They should start with business pain. A strong AI use case needs four things: a clear KPI, a business owner, available data, and a 90-day success target. Without these, the idea may sound exciting but will struggle to get funded or scaled.",
            "hook": "Most AI use cases fail before they even start.",
            "cta": "What KPI would you target first in your function?",
            "carousel_idea": ["Wrong way", "Right way", "KPI", "Data readiness", "90-day target"]
        }
    elif "thumbnail" in lower:
        data = {
            "thumbnail_text": "Pick AI Use Cases Right",
            "layout": "Creator face on right, KPI scorecard on left, bold text centered.",
            "emotion": "Confident and advisory",
            "color_palette": ["deep navy", "white", "cyan accent"],
            "thumbnail_variants": ["AI That Gets Funded", "Stop Bad AI Pilots"]
        }
    elif "calendar" in lower:
        data = {
            "best_day": "Tuesday",
            "best_time": "9:30 AM",
            "platform_plan": "Post short first, then LinkedIn post within 2 hours.",
            "follow_up_topics": ["AI ROI scorecard", "Data readiness", "AI workshop framework"],
            "repurposing_strategy": "Turn the short into LinkedIn text post, carousel, and newsletter snippet."
        }
    else:
        data = {"message": "Mock response", "prompt_preview": prompt[:200]}
    return json.dumps(data, ensure_ascii=False)


class LLMService:
    def __init__(self):
        self.mock = MOCK_LLM
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self._client = None
        if not self.mock:
            from langchain_openai import ChatOpenAI
            self._client = ChatOpenAI(model=self.model, temperature=0.5, api_key=os.getenv("OPENAI_API_KEY"))

    def invoke(self, prompt: str) -> str:
        if self.mock:
            return _mock_response(prompt)
        response = self._client.invoke(prompt)
        return response.content


llm_service = LLMService()
