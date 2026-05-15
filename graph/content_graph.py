from langgraph.graph import StateGraph, END

from agents.mode_router_agent import run_mode_router_agent
from agents.brand_memory_agent import run_brand_memory_agent
from agents.research_agent import run_research_agent
from agents.insight_agent import run_insight_agent
from agents.script_agent import run_script_agent
from agents.storytelling_humanizer_agent import run_storytelling_humanizer_agent
from agents.script_review_agent import run_script_review_agent
from agents.final_script_agent import run_final_script_agent
from agents.visual_agent import run_visual_agent
from agents.image_prompt_agent import run_image_prompt_agent
from agents.linkedin_agent import run_linkedin_agent
from agents.thumbnail_agent import run_thumbnail_agent
from agents.calendar_agent import run_calendar_agent

AGENT_NODES = [
    ("mode_router", run_mode_router_agent),
    ("brand_memory", run_brand_memory_agent),
    ("research", run_research_agent),
    ("insights", run_insight_agent),
    ("draft_script", run_script_agent),
    ("storytelling_humanizer", run_storytelling_humanizer_agent),
    ("script_review", run_script_review_agent),
    ("final_script", run_final_script_agent),
    ("visuals", run_visual_agent),
    ("image_prompts", run_image_prompt_agent),
    ("linkedin", run_linkedin_agent),
    ("thumbnail", run_thumbnail_agent),
    ("calendar", run_calendar_agent),
]


def build_graph(node_wrapper_factory=None):
    workflow = StateGraph(dict)

    for node_name, node_func in AGENT_NODES:
        if node_wrapper_factory:
            workflow.add_node(node_name, node_wrapper_factory(node_name, node_func))
        else:
            workflow.add_node(node_name, node_func)

    workflow.set_entry_point("mode_router")
    workflow.add_edge("mode_router", "brand_memory")
    workflow.add_edge("brand_memory", "research")
    workflow.add_edge("research", "insights")
    workflow.add_edge("insights", "draft_script")
    workflow.add_edge("draft_script", "storytelling_humanizer")
    workflow.add_edge("storytelling_humanizer", "script_review")
    workflow.add_edge("script_review", "final_script")
    workflow.add_edge("final_script", "visuals")
    workflow.add_edge("visuals", "image_prompts")
    workflow.add_edge("image_prompts", "linkedin")
    workflow.add_edge("linkedin", "thumbnail")
    workflow.add_edge("thumbnail", "calendar")
    workflow.add_edge("calendar", END)

    return workflow.compile()
