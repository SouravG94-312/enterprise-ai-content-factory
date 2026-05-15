import json
from services.llm_service import llm_service
from services.json_service import extract_json
from prompts.registry import get_prompt


def run_linkedin_agent(state: dict) -> dict:
    prompt = get_prompt("linkedin").format(
        topic=state["topic"],
        output_mode=state.get("output_mode", "premium_shorts"),
        mode_settings=json.dumps(state.get("mode_settings", {}), ensure_ascii=False),
        brand_memory=json.dumps(state.get("brand_memory", {}), ensure_ascii=False),
        final_script=json.dumps(state.get("final_script", {}), ensure_ascii=False)
    )
    state["linkedin"] = extract_json(llm_service.invoke(prompt))
    return state
