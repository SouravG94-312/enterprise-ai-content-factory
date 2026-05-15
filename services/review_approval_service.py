import uuid
from typing import Any, Dict, List

from sqlalchemy import desc

from extensions import db
from models import ApprovalGate, ContentProject, ReviewFeedback, WorkflowEvent

APPROVAL_GATES = [
    "script_review",
    "image_prompt_approval",
    "thumbnail_approval",
    "raw_video_uploaded",
    "final_video_review",
    "publishing_package_approval",
]


def record_project_event(
    project_id: str,
    event_type: str,
    status: str,
    payload: Dict[str, Any],
    agent_name: str | None = None,
) -> WorkflowEvent:
    event = WorkflowEvent(
        id=str(uuid.uuid4()),
        project_id=project_id,
        event_type=event_type,
        agent_name=agent_name,
        status=status,
        payload=payload,
    )
    db.session.add(event)
    return event


def ensure_approval_gates(project_id: str) -> List[ApprovalGate]:
    existing = {gate.gate_name for gate in ApprovalGate.query.filter_by(project_id=project_id).all()}
    created = []
    for index, gate_name in enumerate(APPROVAL_GATES, start=1):
        if gate_name in existing:
            continue
        gate = ApprovalGate(
            id=str(uuid.uuid4()),
            project_id=project_id,
            gate_name=gate_name,
            gate_order=index,
            status="pending",
        )
        db.session.add(gate)
        created.append(gate)
    if created:
        record_project_event(
            project_id,
            "approval_gates_initialized",
            "completed",
            {"gate_names": [gate.gate_name for gate in created]},
        )
    return ApprovalGate.query.filter_by(project_id=project_id).order_by(ApprovalGate.gate_order).all()


def serialize_project(project: ContentProject, include_detail: bool = False) -> Dict[str, Any]:
    from services.workflow_status_service import workflow_progress

    gates = ApprovalGate.query.filter_by(project_id=str(project.id)).order_by(ApprovalGate.gate_order).all()
    feedback_count = ReviewFeedback.query.filter_by(project_id=str(project.id)).count()
    payload = {
        "id": str(project.id),
        "title": project.title,
        "description": project.description,
        "content_type": project.content_type,
        "audience": project.audience,
        "tone": project.tone,
        "owner": project.owner,
        "status": project.status,
        "metadata": project.metadata_json,
        "created_at": project.created_at.isoformat() if project.created_at else None,
        "updated_at": project.updated_at.isoformat() if project.updated_at else None,
        "feedback_count": feedback_count,
        "approval_gates": [serialize_gate(gate) for gate in gates],
        "workflow_progress": workflow_progress(project.status),
    }
    if include_detail:
        payload["workflow_events"] = [
            serialize_workflow_event(event)
            for event in WorkflowEvent.query.filter_by(project_id=str(project.id))
            .order_by(desc(WorkflowEvent.occurred_at))
            .limit(30)
            .all()
        ]
    return payload


def list_projects() -> List[Dict[str, Any]]:
    projects = ContentProject.query.order_by(desc(ContentProject.created_at)).all()
    return [serialize_project(project) for project in projects]


def get_project(project_id: str) -> Dict[str, Any] | None:
    project = db.session.get(ContentProject, project_id)
    if not project:
        return None
    ensure_approval_gates(project_id)
    db.session.commit()
    return serialize_project(project, include_detail=True)


def update_project_status(project_id: str, status: str) -> Dict[str, Any] | None:
    project = db.session.get(ContentProject, project_id)
    if not project:
        return None
    previous_status = project.status
    project.status = status
    record_project_event(
        project_id,
        "project_status_updated",
        "completed",
        {"previous_status": previous_status, "status": status},
    )
    db.session.commit()
    return serialize_project(project, include_detail=True)


def create_feedback(project_id: str, data: Dict[str, Any]) -> Dict[str, Any] | None:
    if not db.session.get(ContentProject, project_id):
        return None
    feedback = ReviewFeedback(
        id=str(uuid.uuid4()),
        project_id=project_id,
        generated_output_id=data.get("generated_output_id"),
        reviewer=data.get("reviewer"),
        feedback_type=data.get("feedback_type") or data.get("section_name") or "general",
        rating=data.get("rating"),
        comments=data.get("comments") or data.get("feedback") or "",
        feedback_payload={
            "section_name": data.get("section_name"),
            "payload": data.get("payload", {}),
        },
        status="open",
    )
    db.session.add(feedback)
    record_project_event(
        project_id,
        "feedback_created",
        "completed",
        {"feedback_id": feedback.id, "section_name": data.get("section_name")},
    )
    db.session.commit()
    return serialize_feedback(feedback)


def list_feedback(project_id: str) -> List[Dict[str, Any]]:
    feedback_items = (
        ReviewFeedback.query.filter_by(project_id=project_id)
        .order_by(desc(ReviewFeedback.created_at))
        .all()
    )
    return [serialize_feedback(feedback) for feedback in feedback_items]


def update_approval_gate(project_id: str, gate_name: str, data: Dict[str, Any]) -> Dict[str, Any] | None:
    if not db.session.get(ContentProject, project_id):
        return None
    ensure_approval_gates(project_id)
    gate = ApprovalGate.query.filter_by(project_id=project_id, gate_name=gate_name).first()
    if not gate:
        return None
    previous_status = gate.status
    gate.status = data.get("status", "approved")
    gate.approver = data.get("approver")
    gate.decision_notes = data.get("decision_notes") or data.get("notes")
    record_project_event(
        project_id,
        "approval_gate_updated",
        "completed",
        {
            "gate_name": gate_name,
            "previous_status": previous_status,
            "status": gate.status,
            "approver": gate.approver,
        },
    )
    db.session.commit()
    return serialize_gate(gate)


def serialize_gate(gate: ApprovalGate) -> Dict[str, Any]:
    return {
        "id": str(gate.id),
        "project_id": str(gate.project_id) if gate.project_id else None,
        "gate_name": gate.gate_name,
        "gate_order": gate.gate_order,
        "status": gate.status,
        "approver": gate.approver,
        "decision_notes": gate.decision_notes,
        "decided_at": gate.decided_at.isoformat() if gate.decided_at else None,
        "created_at": gate.created_at.isoformat() if gate.created_at else None,
        "updated_at": gate.updated_at.isoformat() if gate.updated_at else None,
    }


def serialize_feedback(feedback: ReviewFeedback) -> Dict[str, Any]:
    return {
        "id": str(feedback.id),
        "project_id": str(feedback.project_id) if feedback.project_id else None,
        "generated_output_id": str(feedback.generated_output_id) if feedback.generated_output_id else None,
        "reviewer": feedback.reviewer,
        "feedback_type": feedback.feedback_type,
        "rating": feedback.rating,
        "comments": feedback.comments,
        "feedback_payload": feedback.feedback_payload,
        "status": feedback.status,
        "created_at": feedback.created_at.isoformat() if feedback.created_at else None,
        "updated_at": feedback.updated_at.isoformat() if feedback.updated_at else None,
    }


def serialize_workflow_event(event: WorkflowEvent) -> Dict[str, Any]:
    return {
        "id": str(event.id),
        "project_id": str(event.project_id) if event.project_id else None,
        "event_type": event.event_type,
        "agent_name": event.agent_name,
        "status": event.status,
        "payload": event.payload,
        "occurred_at": event.occurred_at.isoformat() if event.occurred_at else None,
    }
