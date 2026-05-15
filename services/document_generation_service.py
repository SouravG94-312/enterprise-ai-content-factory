import json
import os
import uuid
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy import desc

from extensions import db
from models import ContentProject, DocumentAsset, GeneratedOutput
from services.generation_persistence_service import record_workflow_event

DOCUMENT_TYPES = {
    "ai_use_case_scorecard_pdf": {
        "template": "ai_use_case_scorecard.json",
        "title": "AI Use Case Scorecard",
        "format": "pdf",
    },
    "workshop_canvas_pdf": {
        "template": "workshop_canvas.json",
        "title": "Workshop Canvas",
        "format": "pdf",
    },
    "linkedin_carousel_outline_pdf": {
        "template": "linkedin_carousel_outline.json",
        "title": "LinkedIn Carousel Outline",
        "format": "pdf",
    },
    "checklist_excel": {
        "template": "checklist_excel.json",
        "title": "Checklist",
        "format": "xlsx",
    },
}


def media_root() -> Path:
    return Path(os.getenv("MEDIA_ROOT", "media")).resolve()


def templates_root() -> Path:
    return Path(os.getenv("BRAND_TEMPLATE_ROOT", "brand/templates")).resolve()


def project_document_dir(project_id: str) -> Path:
    folder = media_root() / "documents" / project_id
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def generate_project_document(project_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
    project = db.session.get(ContentProject, project_id)
    if not project:
        raise LookupError(f"No project found for project_id={project_id}")

    document_type = data.get("document_type") or data.get("template_id")
    if document_type not in DOCUMENT_TYPES:
        raise ValueError(f"Unsupported document_type. Choose one of: {', '.join(DOCUMENT_TYPES)}")

    outputs = latest_outputs_by_section(project_id)
    if not outputs:
        raise LookupError("No generated outputs found for this project.")

    spec = DOCUMENT_TYPES[document_type]
    template = load_template(spec["template"])
    document_id = str(uuid.uuid4())
    folder = project_document_dir(project_id)
    title = data.get("title") or template.get("title") or spec["title"]
    filename = f"{document_id}_{document_type}.{spec['format']}"
    file_path = folder / filename

    if spec["format"] == "xlsx":
        write_checklist_excel(file_path, project, outputs, template)
    else:
        write_pdf_document(file_path, project, outputs, template, document_type)

    asset = DocumentAsset(
        id=document_id,
        project_id=project_id,
        generated_output_id=outputs.get("full_output", {}).get("id"),
        title=title,
        document_type=document_type,
        uri=str(file_path),
        file_path=str(file_path),
        format=spec["format"],
        status="generated",
        metadata_json={
            "template": spec["template"],
            "sections": template.get("sections", []),
            "source_sections": list(outputs.keys()),
        },
    )
    db.session.add(asset)
    record_workflow_event(
        project_id=project_id,
        topic_id=outputs.get("full_output", {}).get("topic_id") or "",
        event_type="document_generated",
        agent_name="document_generation_service",
        status="completed",
        payload={"document_id": document_id, "document_type": document_type, "file_path": str(file_path)},
    )
    db.session.commit()
    return serialize_document_asset(asset)


def list_project_documents(project_id: str) -> List[Dict[str, Any]]:
    documents = (
        DocumentAsset.query.filter_by(project_id=project_id)
        .order_by(desc(DocumentAsset.created_at))
        .all()
    )
    return [serialize_document_asset(document) for document in documents]


def get_project_document(project_id: str, document_id: str) -> DocumentAsset | None:
    return DocumentAsset.query.filter_by(project_id=project_id, id=document_id).first()


def get_document_download_path(project_id: str, document_id: str) -> Path | None:
    document = get_project_document(project_id, document_id)
    if not document or not document.file_path:
        return None
    path = Path(document.file_path)
    return path if path.exists() else None


def latest_outputs_by_section(project_id: str) -> Dict[str, Dict[str, Any]]:
    outputs = GeneratedOutput.query.filter_by(project_id=project_id, is_latest=True).all()
    return {
        output.section_name: {
            "id": output.id,
            "topic_id": output.topic_id,
            "payload": output.payload or {},
            "topic": output.topic,
        }
        for output in outputs
    }


def load_template(template_name: str) -> Dict[str, Any]:
    path = templates_root() / template_name
    if not path.exists():
        return {"title": template_name, "accent_color": "#2563EB", "sections": []}
    return json.loads(path.read_text(encoding="utf-8"))


def write_pdf_document(path: Path, project: ContentProject, outputs: Dict[str, Dict[str, Any]], template: Dict[str, Any], document_type: str) -> None:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path), pagesize=letter, title=template.get("title", project.title))
    story = [
        Paragraph(template.get("title", "Generated Document"), styles["Title"]),
        Paragraph(project.title, styles["Heading2"]),
        Spacer(1, 18),
    ]

    if document_type == "linkedin_carousel_outline_pdf":
        linkedin = outputs.get("linkedin", {}).get("payload", {})
        slides = linkedin.get("carousel_idea") or []
        rows = [["Slide", "Title", "Content"]]
        for index, slide in enumerate(slides or [], start=1):
            if isinstance(slide, dict):
                rows.append([str(index), slide.get("title", ""), slide.get("content", "")])
            else:
                rows.append([str(index), f"Slide {index}", str(slide)])
        story.append(styled_table(rows, colors.HexColor(template.get("accent_color", "#2563EB"))))
        story.append(Spacer(1, 12))
        story.append(Paragraph("Caption", styles["Heading3"]))
        story.append(Paragraph(safe_text(linkedin.get("post", "")), styles["BodyText"]))
    elif document_type == "workshop_canvas_pdf":
        sections = workshop_canvas_sections(outputs)
        rows = [[name, value] for name, value in sections.items()]
        story.append(styled_table([["Canvas Area", "Inputs"], *rows], colors.HexColor(template.get("accent_color", "#0F766E"))))
    else:
        rows = [["Criteria", "Prompt", "Score"]]
        for item in scorecard_rows(outputs):
            rows.append([item["criteria"], item["prompt"], "1  2  3  4  5"])
        story.append(styled_table(rows, colors.HexColor(template.get("accent_color", "#2563EB"))))
        story.append(Spacer(1, 12))
        story.append(Paragraph("Decision Rule", styles["Heading3"]))
        story.append(Paragraph("Prioritize high-impact, feasible, low-risk use cases with a named owner, KPI, baseline, and 90-day target.", styles["BodyText"]))

    doc.build(story)


def styled_table(rows, accent_color):
    from reportlab.lib import colors
    from reportlab.platypus import Table, TableStyle

    table = Table(rows, repeatRows=1, colWidths=None)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), accent_color),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ]
        )
    )
    return table


def write_checklist_excel(path: Path, project: ContentProject, outputs: Dict[str, Dict[str, Any]], template: Dict[str, Any]) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Checklist"
    sheet.append([template.get("title", "Checklist"), project.title, ""])
    sheet.append(["Item", "Owner", "Done"])
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=template.get("accent_color", "#16A34A").replace("#", ""))
    for cell in sheet[2]:
        cell.font = Font(bold=True)

    for item in checklist_rows(outputs):
        sheet.append([item, "", "No"])
    sheet.column_dimensions["A"].width = 72
    sheet.column_dimensions["B"].width = 22
    sheet.column_dimensions["C"].width = 14
    workbook.save(path)


def scorecard_rows(outputs: Dict[str, Dict[str, Any]]) -> List[Dict[str, str]]:
    return [
        {"criteria": "Business Value", "prompt": "What P&L, cost, growth, or risk lever does this use case move?"},
        {"criteria": "Frequency", "prompt": "How often does this decision or workflow occur?"},
        {"criteria": "Data Readiness", "prompt": "Are usable histories, documents, labels, and access rights available?"},
        {"criteria": "Integration Feasibility", "prompt": "Can this fit into the current workflow and systems of record?"},
        {"criteria": "Risk and HITL", "prompt": "What human review, guardrails, and audit trails are required?"},
        {"criteria": "Reusable Pattern", "prompt": "Can this architecture be reused across other workflows?"},
    ]


def workshop_canvas_sections(outputs: Dict[str, Dict[str, Any]]) -> Dict[str, str]:
    insights = outputs.get("insights", {}).get("payload", {})
    research = outputs.get("research", {}).get("payload", {})
    script = outputs.get("final_script", {}).get("payload", {})
    return {
        "Problem": safe_text(insights.get("core_angle") or outputs.get("full_output", {}).get("topic", "")),
        "Stakeholders": safe_text(research.get("audience_pain_points", [])),
        "Workflow": safe_text(research.get("key_frameworks", [])),
        "Data": "List source systems, owners, quality gaps, and ground truth.",
        "Risks": "Define policy, PII, compliance, brand, and human approval gates.",
        "90-Day Pilot": safe_text(script.get("cta") or script.get("hook") or "Define owner, KPI, baseline, and target."),
    }


def checklist_rows(outputs: Dict[str, Dict[str, Any]]) -> List[str]:
    rows = [
        "Confirm project owner and approval gate owners",
        "Validate final script has been reviewed",
        "Approve image prompts and thumbnail concept",
        "Confirm data, KPI, baseline, and 90-day target",
        "Prepare LinkedIn carousel and caption package",
        "Export final publishing package",
    ]
    final_script = outputs.get("final_script", {}).get("payload", {})
    for note in final_script.get("recording_notes", []) if isinstance(final_script, dict) else []:
        rows.append(f"Recording note: {note}")
    return rows


def safe_text(value: Any) -> str:
    if isinstance(value, list):
        return "; ".join(str(item) for item in value)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False)
    return str(value or "")


def serialize_document_asset(document: DocumentAsset) -> Dict[str, Any]:
    return {
        "id": str(document.id),
        "project_id": str(document.project_id) if document.project_id else None,
        "generated_output_id": str(document.generated_output_id) if document.generated_output_id else None,
        "title": document.title,
        "document_type": document.document_type,
        "uri": document.uri,
        "file_path": document.file_path,
        "format": document.format,
        "status": document.status,
        "metadata": document.metadata_json,
        "created_at": document.created_at.isoformat() if document.created_at else None,
        "updated_at": document.updated_at.isoformat() if document.updated_at else None,
    }
