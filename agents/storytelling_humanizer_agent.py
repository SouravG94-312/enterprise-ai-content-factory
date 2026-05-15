import json
from services.llm_service import llm_service
from services.json_service import extract_json
from prompts.registry import get_prompt


def run_storytelling_humanizer_agent(state: dict) -> dict:
    prompt = get_prompt("storytelling_humanizer").format(
        topic=state["topic"],
        duration=state["duration"],
        content_type=state["content_type"],
        output_mode=state.get("output_mode", "premium_shorts"),
        brand_memory=json.dumps(state.get("brand_memory", {}), ensure_ascii=False),
        draft_script=json.dumps(state.get("draft_script", {}), ensure_ascii=False),
        insights=json.dumps(state.get("insights", {}), ensure_ascii=False)
    )
    state["humanized_script"] = extract_json(llm_service.invoke(prompt))
    return state
