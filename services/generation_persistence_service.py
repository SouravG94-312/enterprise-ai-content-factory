import os
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List

from sqlalchemy import desc

from extensions import db
from graph.content_graph import AGENT_NODES, build_graph
from models import ContentProject, GeneratedOutput, WorkflowEvent
from prompts.registry import DEFAULT_PROMPT_VERSION
from services.id_service import generate_topic_id
from services.llm_service import llm_service
from services.review_approval_service import ensure_approval_gates
from services.storage_service import save_content

WORKFLOW_VERSION = "v2.3"

SECTION_BY_AGENT = {
    "mode_router": "mode_settings",
    "brand_memory": "brand_memory",
    "research": "research",
    "insights": "insights",
    "draft_script": "draft_script",
    "storytelling_humanizer": "humanized_script",
    "script_review": "script_review",
    "final_script": "final_script",
    "visuals": "visuals",
    "image_prompts": "image_prompts",
    "linkedin": "linkedin",
    "thumbnail": "thumbnail",
    "calendar": "calendar",
}


def utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_project_from_request(req, project_id: str | None = None) -> ContentProject:
    project = ContentProject(
        id=project_id or str(uuid.uuid4()),
        title=req.topic,
        description=None,
        content_type=req.content_type,
        audience=req.audience,
        tone=req.tone,
        owner=req.creator_positioning,
        status="generating",
        metadata_json={
            "duration": req.duration,
            "creator_positioning": req.creator_positioning,
            "output_mode": req.output_mode,
        },
    )
    db.session.add(project)
    db.session.flush()
    return project


def get_or_create_project(project_id: str, req) -> ContentProject:
    project = db.session.get(ContentProject, project_id)
    if project:
        project.status = "generating"
        project.content_type = project.content_type or req.content_type
        project.audience = project.audience or req.audience
        project.tone = project.tone or req.tone
        return project
    return create_project_from_request(req, project_id=project_id)


def build_initial_state(req, project_id: str, topic_id: str | None = None) -> Dict[str, Any]:
    return {
        "project_id": project_id,
        "topic_id": topic_id or generate_topic_id(),
        "topic": req.topic,
        "duration": req.duration,
        "content_type": req.content_type,
        "audience": req.audience,
        "tone": req.tone,
        "creator_positioning": req.creator_positioning,
        "include_calendar": req.include_calendar,
        "include_thumbnail": req.include_thumbnail,
        "include_image_prompts": req.include_image_prompts,
        "output_mode": req.output_mode,
        "metadata": {
            "created_at_utc": utc_iso(),
            "workflow_version": WORKFLOW_VERSION,
            "model_name": llm_service.model,
            "agent_flow": [name for name, _ in AGENT_NODES],
        },
    }


def section_payload_for_agent(agent_name: str, state: Dict[str, Any]) -> Any:
    section_name = SECTION_BY_AGENT[agent_name]
    if agent_name == "mode_router":
        return {
            "output_mode": state.get("output_mode"),
            "mode_settings": state.get("mode_settings", {}),
        }
    return state.get(section_name, {})


def record_workflow_event(
    project_id: str,
    topic_id: str,
    event_type: str,
    agent_name: str | None,
    status: str,
    payload: Dict[str, Any],
) -> None:
    db.session.add(
        WorkflowEvent(
            id=str(uuid.uuid4()),
            project_id=project_id,
            event_type=event_type,
            agent_name=agent_name,
            status=status,
            payload={**payload, "topic_id": topic_id},
        )
    )


def save_generated_section(
    project_id: str,
    topic_id: str,
    state: Dict[str, Any],
    section_name: str,
    agent_name: str,
    payload: Any,
    status: str = "generated",
    json_export_path: str | None = None,
) -> GeneratedOutput:
    metadata = {
        "created_at_utc": utc_iso(),
        "workflow_version": WORKFLOW_VERSION,
        "model_name": llm_service.model,
        "prompt_version": DEFAULT_PROMPT_VERSION,
    }
    output = GeneratedOutput(
        id=str(uuid.uuid4()),
        project_id=project_id,
        topic_id=topic_id,
        section_name=section_name,
        agent_name=agent_name,
        prompt_version=DEFAULT_PROMPT_VERSION,
        model_name=llm_service.model,
        workflow_version=WORKFLOW_VERSION,
        topic=state.get("topic", ""),
        duration=state.get("duration"),
        content_type=state.get("content_type", ""),
        output_mode=state.get("output_mode"),
        payload=payload if isinstance(payload, dict) else {"value": payload},
        json_export_path=json_export_path,
        status=status,
        is_latest=True,
        metadata_json=metadata,
    )
    db.session.add(output)
    db.session.flush()
    return output


def make_persistent_node(project_id: str, topic_id: str) -> Callable:
    def factory(agent_name: str, node_func: Callable[[dict], dict]) -> Callable[[dict], dict]:
        def wrapped_node(state: dict) -> dict:
            try:
                next_state = node_func(state)
                section_name = SECTION_BY_AGENT[agent_name]
                save_generated_section(
                    project_id=project_id,
                    topic_id=topic_id,
                    state=next_state,
                    section_name=section_name,
                    agent_name=agent_name,
                    payload=section_payload_for_agent(agent_name, next_state),
                )
                record_workflow_event(
                    project_id=project_id,
                    topic_id=topic_id,
                    event_type="agent_completed",
                    agent_name=agent_name,
                    status="completed",
                    payload={"section_name": section_name},
                )
                db.session.commit()
                return next_state
            except Exception as exc:
                db.session.rollback()
                record_workflow_event(
                    project_id=project_id,
                    topic_id=topic_id,
                    event_type="agent_failed",
                    agent_name=agent_name,
                    status="failed",
                    payload={"error": str(exc), "section_name": SECTION_BY_AGENT.get(agent_name)},
                )
                db.session.commit()
                raise

        return wrapped_node

    return factory


def json_export_enabled() -> bool:
    return os.getenv("ENABLE_JSON_EXPORT", "true").lower() in {"1", "true", "yes", "on"}


def generate_for_project(req, project_id: str | None = None) -> Dict[str, Any]:
    project = create_project_from_request(req, project_id) if project_id is None else get_or_create_project(project_id, req)
    project_id_str = str(project.id)
    topic_id = generate_topic_id()
    initial_state = build_initial_state(req, project_id_str, topic_id)
    db.session.commit()

    persistent_graph = build_graph(node_wrapper_factory=make_persistent_node(project_id_str, topic_id))
    final_output = persistent_graph.invoke(initial_state)
    final_output.setdefault("metadata", {})
    final_output["metadata"]["project_id"] = project_id_str
    final_output["metadata"]["model_name"] = llm_service.model

    file_path = None
    if json_export_enabled():
        file_path = save_content(topic_id, final_output)
        final_output["metadata"]["file_path"] = file_path

    save_generated_section(
        project_id=project_id_str,
        topic_id=topic_id,
        state=final_output,
        section_name="full_output",
        agent_name="content_graph",
        payload=final_output,
        json_export_path=file_path,
    )
    record_workflow_event(
        project_id=project_id_str,
        topic_id=topic_id,
        event_type="generation_completed",
        agent_name="content_graph",
        status="completed",
        payload={"section_name": "full_output"},
    )
    from services.visual_asset_service import materialize_visual_assets

    materialize_visual_assets(project_id_str, topic_id, final_output)
    project.status = "content_generated"
    ensure_approval_gates(project_id_str)
    db.session.commit()
    return final_output


def list_project_outputs(project_id: str) -> List[Dict[str, Any]]:
    outputs = (
        GeneratedOutput.query.filter_by(project_id=project_id, is_latest=True)
        .order_by(desc(GeneratedOutput.created_at))
        .all()
    )
    return [serialize_output_summary(output) for output in outputs]


def get_project_output_section(project_id: str, section_name: str) -> Dict[str, Any] | None:
    output = (
        GeneratedOutput.query.filter_by(project_id=project_id, section_name=section_name, is_latest=True)
        .order_by(desc(GeneratedOutput.created_at))
        .first()
    )
    return serialize_output(output) if output else None


def serialize_output_summary(output: GeneratedOutput) -> Dict[str, Any]:
    return {
        "id": str(output.id),
        "project_id": str(output.project_id),
        "topic_id": str(output.topic_id),
        "section_name": output.section_name,
        "agent_name": output.agent_name,
        "prompt_version": output.prompt_version,
        "model_name": output.model_name,
        "status": output.status,
        "is_latest": output.is_latest,
        "created_at": output.created_at.isoformat() if output.created_at else None,
    }


def serialize_output(output: GeneratedOutput) -> Dict[str, Any]:
    return {
        **serialize_output_summary(output),
        "topic": output.topic,
        "duration": output.duration,
        "content_type": output.content_type,
        "output_mode": output.output_mode,
        "payload": output.payload,
        "metadata": output.metadata_json,
        "json_export_path": output.json_export_path,
    }
