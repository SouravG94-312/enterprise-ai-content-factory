from services.mode_service import resolve_output_mode, get_mode_settings


def run_mode_router_agent(state: dict) -> dict:
    requested_mode = state.get("output_mode") or state.get("mode")
    mode = resolve_output_mode(requested_mode, state.get("content_type", "youtube_shorts"))
    state["output_mode"] = mode
    state["mode_settings"] = get_mode_settings(mode)
    state.setdefault("metadata", {})["output_mode"] = mode
    state["metadata"]["mode_settings"] = state["mode_settings"]
    return state
