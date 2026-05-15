import json
import uuid
from typing import Any, Dict

from sqlalchemy import desc

from extensions import db
from models import BrandProfile, ContentProject, GeneratedOutput
from prompts.registry import DEFAULT_PROMPT_VERSION
from services.generation_persistence_service import WORKFLOW_VERSION, record_workflow_event, utc_iso
from services.json_service import extract_json
from services.llm_service import llm_service


def latest_section(project_id: str, section_name: str) -> GeneratedOutput | None:
    return (
        GeneratedOutput.query.filter_by(project_id=project_id, section_name=section_name, is_latest=True)
        .order_by(desc(GeneratedOutput.created_at))
        .first()
    )


def load_brand_context(project: ContentProject) -> Dict[str, Any]:
    if project.brand_profile_id:
        profile = db.session.get(BrandProfile, project.brand_profile_id)
        if profile:
            return {
                "creator_name": profile.creator_name,
                "positioning": profile.positioning,
                "tone": profile.tone,
                "profile_payload": profile.profile_payload,
            }
    return {
        "creator_name": project.owner,
        "positioning": project.owner,
        "tone": project.tone,
        "profile_payload": {},
    }


def build_modification_prompt(
    section_name: str,
    section_payload: Dict[str, Any],
    instruction: str,
    preserve_constraints: bool,
    brand_context: Dict[str, Any],
) -> str:
    return f"""
You are a section modification specialist for a Personal Branding AI Content Factory.

Modify only the requested section and return valid JSON only.

Section name:
{section_name}

Instruction:
{instruction}

Preserve constraints:
{preserve_constraints}

Brand context:
{json.dumps(brand_context, ensure_ascii=False)}

Current section JSON:
{json.dumps(section_payload, ensure_ascii=False)}

Rules:
- Keep the same general JSON shape unless the instruction requires a small addition.
- Do not change unrelated sections.
- Preserve brand voice, safety constraints, and unsupported-claims avoidance.
- Return only the modified section JSON object.
"""


def modify_project_section(project_id: str, data: Dict[str, Any]) -> Dict[str, Any] | None:
    section_name = data.get("section_name")
    instruction = data.get("instruction")
    preserve_constraints = data.get("preserve_constraints", True)
    if not section_name or not instruction:
        raise ValueError("section_name and instruction are required")

    project = db.session.get(ContentProject, project_id)
    if not project:
        return None

    previous = latest_section(project_id, section_name)
    if not previous:
        raise LookupError(f"No latest section found for section_name={section_name}")

    brand_context = load_brand_context(project)
    prompt = build_modification_prompt(
        section_name=section_name,
        section_payload=previous.payload or {},
        instruction=instruction,
        preserve_constraints=preserve_constraints,
        brand_context=brand_context,
    )
    modified_payload = extract_json(llm_service.invoke(prompt))

    previous.is_latest = False
    metadata = {
        **(previous.metadata_json or {}),
        "modified_at_utc": utc_iso(),
        "modification_instruction": instruction,
        "preserve_constraints": preserve_constraints,
        "previous_output_id": str(previous.id),
    }
    new_output = GeneratedOutput(
        id=str(uuid.uuid4()),
        project_id=project_id,
        topic_id=str(previous.topic_id),
        section_name=section_name,
        agent_name=f"{previous.agent_name or section_name}_modifier",
        prompt_version=DEFAULT_PROMPT_VERSION,
        model_name=llm_service.model,
        workflow_version=WORKFLOW_VERSION,
        topic=previous.topic,
        duration=previous.duration,
        content_type=previous.content_type,
        output_mode=previous.output_mode,
        payload=modified_payload,
        status="generated",
        is_latest=True,
        metadata_json=metadata,
    )
    db.session.add(new_output)
    record_workflow_event(
        project_id=project_id,
        topic_id=str(previous.topic_id),
        event_type="section_modified",
        agent_name="section_modifier",
        status="completed",
        payload={
            "section_name": section_name,
            "instruction": instruction,
            "previous_output_id": str(previous.id),
            "new_output_id": str(new_output.id),
        },
    )
    db.session.commit()
    return serialize_modified_output(new_output, previous)


def serialize_modified_output(output: GeneratedOutput, previous: GeneratedOutput) -> Dict[str, Any]:
    return {
        "id": str(output.id),
        "previous_output_id": str(previous.id),
        "project_id": str(output.project_id),
        "topic_id": str(output.topic_id),
        "section_name": output.section_name,
        "agent_name": output.agent_name,
        "prompt_version": output.prompt_version,
        "model_name": output.model_name,
        "is_latest": output.is_latest,
        "payload": output.payload,
        "metadata": output.metadata_json,
        "created_at": output.created_at.isoformat() if output.created_at else None,
    }
