import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

from extensions import db
from models import ApprovalGate, ContentProject, WorkflowEvent
from services.review_approval_service import ensure_approval_gates, serialize_project

WORKFLOW_STAGES = [
    "topic_created",
    "content_generated",
    "script_review",
    "script_approved",
    "image_prompts_generated",
    "image_prompts_approved",
    "images_generated_or_uploaded",
    "raw_video_uploaded",
    "video_processing",
    "final_video_ready",
    "final_video_approved",
    "documents_generated",
    "publishing_package_ready",
    "published",
    "analytics_available",
]

APPROVAL_STATUSES = ["pending", "approved", "rejected", "skipped", "archived"]

STAGE_INDEX = {stage: index for index, stage in enumerate(WORKFLOW_STAGES)}

APPROVAL_GATE_BY_STAGE = {
    "script_review": ("script_review", "pending"),
    "script_approved": ("script_review", "approved"),
    "image_prompts_approved": ("image_prompt_approval", "approved"),
    "raw_video_uploaded": ("raw_video_uploaded", "approved"),
    "final_video_approved": ("final_video_review", "approved"),
    "publishing_package_ready": ("publishing_package_approval", "approved"),
}


class InvalidWorkflowTransition(ValueError):
    pass


def normalize_stage(stage: str | None) -> str:
    if stage in WORKFLOW_STAGES:
        return stage
    legacy_map = {
        "draft": "topic_created",
        "generating": "topic_created",
        "review": "content_generated",
        "approved": "final_video_approved",
        "published": "published",
        "failed": "content_generated",
    }
    return legacy_map.get(stage or "", "topic_created")


def workflow_progress(current_stage: str | None) -> List[Dict[str, Any]]:
    normalized = normalize_stage(current_stage)
    current_index = STAGE_INDEX[normalized]
    return [
        {
            "stage": stage,
            "order": index + 1,
            "status": "completed" if index < current_index else "current" if index == current_index else "pending",
        }
        for stage, index in STAGE_INDEX.items()
    ]


def transition_project(project_id: str, target_stage: str, actor: str | None = None, payload: Dict[str, Any] | None = None) -> Dict[str, Any] | None:
    if target_stage not in STAGE_INDEX:
        raise InvalidWorkflowTransition(f"Unknown workflow stage: {target_stage}")

    project = db.session.get(ContentProject, project_id)
    if not project:
        return None

    previous_stage = normalize_stage(project.status)
    if not can_transition(previous_stage, target_stage):
        raise InvalidWorkflowTransition(f"Invalid transition from {previous_stage} to {target_stage}")

    ensure_approval_gates(project_id)
    project.status = target_stage
    update_related_gate(project_id, target_stage, actor)
    event = WorkflowEvent(
        id=str(uuid.uuid4()),
        project_id=project_id,
        event_type="workflow_transition",
        agent_name=actor or "workflow_status_service",
        status="completed",
        payload={
            "previous_stage": previous_stage,
            "target_stage": target_stage,
            **(payload or {}),
        },
    )
    db.session.add(event)
    db.session.commit()
    return serialize_project(project, include_detail=True)


def can_transition(previous_stage: str, target_stage: str) -> bool:
    previous_index = STAGE_INDEX[previous_stage]
    target_index = STAGE_INDEX[target_stage]
    return target_index == previous_index or target_index == previous_index + 1


def update_related_gate(project_id: str, target_stage: str, actor: str | None) -> None:
    gate_config = APPROVAL_GATE_BY_STAGE.get(target_stage)
    if not gate_config:
        return
    gate_name, status = gate_config
    gate = ApprovalGate.query.filter_by(project_id=project_id, gate_name=gate_name).first()
    if not gate:
        return
    gate.status = status
    if status == "approved":
        gate.approver = actor or gate.approver or "workflow"
        gate.decided_at = datetime.now(timezone.utc)


def workflow_constants() -> Dict[str, List[str]]:
    return {"workflow_stages": WORKFLOW_STAGES, "approval_statuses": APPROVAL_STATUSES}
