import json
from services.llm_service import llm_service
from services.json_service import extract_json
from prompts.registry import get_prompt


def run_final_script_agent(state: dict) -> dict:
    prompt = get_prompt("final_script").format(
        topic=state["topic"],
        duration=state["duration"],
        content_type=state["content_type"],
        output_mode=state.get("output_mode", "premium_shorts"),
        mode_settings=json.dumps(state.get("mode_settings", {}), ensure_ascii=False),
        brand_memory=json.dumps(state.get("brand_memory", {}), ensure_ascii=False),
        humanized_script=json.dumps(state.get("humanized_script", state.get("draft_script", {})), ensure_ascii=False),
        script_review=json.dumps(state.get("script_review", {}), ensure_ascii=False)
    )
    state["final_script"] = extract_json(llm_service.invoke(prompt))
    return state
