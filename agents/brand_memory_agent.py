from services.brand_service import load_brand_memory


def run_brand_memory_agent(state: dict) -> dict:
    brand_memory = load_brand_memory()
    state["brand_memory"] = brand_memory
    if not state.get("creator_positioning"):
        state["creator_positioning"] = brand_memory.get("brand_positioning", "Enterprise AI Insider")
    state.setdefault("metadata", {})["brand_memory_loaded"] = True
    return state
