import json
from services.llm_service import llm_service
from services.json_service import extract_json
from prompts.registry import get_prompt


def run_thumbnail_agent(state: dict) -> dict:
    if not state.get("include_thumbnail", True):
        state["thumbnail"] = {}
        return state
    prompt = get_prompt("thumbnail").format(
        topic=state["topic"],
        output_mode=state.get("output_mode", "premium_shorts"),
        mode_settings=json.dumps(state.get("mode_settings", {}), ensure_ascii=False),
        brand_memory=json.dumps(state.get("brand_memory", {}), ensure_ascii=False),
        final_script=json.dumps(state.get("final_script", {}), ensure_ascii=False)
    )
    state["thumbnail"] = extract_json(llm_service.invoke(prompt))
    return state
