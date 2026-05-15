import json
from services.llm_service import llm_service
from services.json_service import extract_json
from services.visual_brand_service import load_visual_brand_memory
from prompts.registry import get_prompt


def run_image_prompt_agent(state: dict) -> dict:
    """Generate image-generation prompts for visual assets.

    This agent does not create images. It creates copy-paste-ready prompts that can be used
    later in image generation tools.
    """
    if not state.get("include_image_prompts", True):
        state["image_prompts"] = {}
        return state

    visual_brand_memory = load_visual_brand_memory()
    state["visual_brand_memory"] = visual_brand_memory

    prompt = get_prompt("image_prompt").format(
        topic=state["topic"],
        content_type=state["content_type"],
        output_mode=state.get("output_mode", "premium_shorts"),
        mode_settings=json.dumps(state.get("mode_settings", {}), ensure_ascii=False),
        brand_memory=json.dumps(state.get("brand_memory", {}), ensure_ascii=False),
        visual_brand_memory=json.dumps(visual_brand_memory, ensure_ascii=False),
        final_script=json.dumps(state.get("final_script", {}), ensure_ascii=False),
        visuals=json.dumps(state.get("visuals", {}), ensure_ascii=False)
    )
    state["image_prompts"] = extract_json(llm_service.invoke(prompt))
    return state
