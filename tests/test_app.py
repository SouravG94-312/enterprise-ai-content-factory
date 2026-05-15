import os
from io import BytesIO
from pathlib import Path
os.environ["MOCK_LLM"] = "true"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from app import app
from extensions import db
from sqlalchemy import text
from models import (
    ApprovalGate,
    BrandAsset,
    BrandProfile,
    ContentProject,
    DocumentAsset,
    GeneratedOutput,
    PlatformMetric,
    ReviewFeedback,
    VideoAsset,
    VisualAsset,
    WorkflowEvent,
)
from services.review_approval_service import APPROVAL_GATES

with app.app_context():
    connection = db.session.connection()
    for schema_name in ["branding", "content", "media", "workflow", "analytics"]:
        connection.execute(text(f"ATTACH DATABASE ':memory:' AS {schema_name}"))
    db.create_all()


def test_health():
    client = app.test_client()
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "healthy"


def test_database_health():
    client = app.test_client()
    res = client.get("/api/v1/health/db")
    assert res.status_code == 200
    assert res.get_json()["database"] == "reachable"


def test_database_models_are_registered():
    expected_tables = {
        "content.content_project",
        "content.generated_output",
        "content.review_feedback",
        "workflow.approval_gate",
        "workflow.workflow_event",
        "branding.brand_profile",
        "branding.brand_asset",
        "media.visual_asset",
        "media.video_asset",
        "media.document_asset",
        "analytics.platform_metric",
    }
    assert expected_tables.issubset(set(db.metadata.tables.keys()))


def test_model_schema_assignments():
    assert ContentProject.__table__.schema == "content"
    assert GeneratedOutput.__table__.schema == "content"
    assert ReviewFeedback.__table__.schema == "content"
    assert ApprovalGate.__table__.schema == "workflow"
    assert WorkflowEvent.__table__.schema == "workflow"
    assert BrandProfile.__table__.schema == "branding"
    assert BrandAsset.__table__.schema == "branding"
    assert VisualAsset.__table__.schema == "media"
    assert VideoAsset.__table__.schema == "media"
    assert DocumentAsset.__table__.schema == "media"
    assert PlatformMetric.__table__.schema == "analytics"


def test_model_instances_can_be_created():
    project = ContentProject(id="project-1", title="AI Use Case Series", content_type="youtube_shorts")
    output = GeneratedOutput(
        id="output-1",
        topic_id="topic-1",
        project_id="project-1",
        section_name="final_script",
        agent_name="final_script",
        topic="How to Identify High-Value AI Use Cases",
        content_type="youtube_shorts",
        payload={"final_script": {"hook": "Start with decisions, not tools."}},
    )
    brand = BrandProfile(id="brand-1", creator_name="Sourav Ghosh")
    visual = VisualAsset(
        id="visual-1",
        project_id="project-1",
        asset_name="Impact Feasibility Matrix",
        asset_type="framework_visual",
        status="draft",
    )
    video = VideoAsset(
        id="video-1",
        project_id="project-1",
        title="Raw recording",
        file_path="media/raw_videos/project-1/raw.mp4",
        final_file_path="media/final_videos/project-1/final.mp4",
        status="uploaded",
    )
    document = DocumentAsset(
        id="document-1",
        project_id="project-1",
        title="AI Use Case Scorecard",
        document_type="ai_use_case_scorecard_pdf",
        file_path="media/documents/project-1/scorecard.pdf",
        format="pdf",
        status="generated",
    )

    assert project.title == "AI Use Case Series"
    assert output.payload["final_script"]["hook"]
    assert brand.creator_name == "Sourav Ghosh"
    assert visual.asset_type == "framework_visual"
    assert video.status == "uploaded"
    assert document.format == "pdf"


def test_generate_content():
    client = app.test_client()
    payload = {
        "topic": "How to Identify High-Value AI Use Cases in Enterprises",
        "duration": "60 seconds",
        "content_type": "youtube_shorts"
    }
    res = client.post("/generate-content", json=payload)
    assert res.status_code == 200
    data = res.get_json()
    assert data["topic_id"]
    assert "research" in data
    assert "insights" in data
    assert "draft_script" in data
    assert "script_review" in data
    assert "final_script" in data
    assert "visuals" in data
    assert "linkedin" in data
    assert data["metadata"]["project_id"]

    with app.app_context():
        outputs = GeneratedOutput.query.filter_by(project_id=data["metadata"]["project_id"]).all()
        section_names = {output.section_name for output in outputs}
        assert "full_output" in section_names
        assert "research" in section_names
        assert "final_script" in section_names
        assert all(output.model_name for output in outputs)
        assert all(output.prompt_version for output in outputs)
        assert all(output.is_latest for output in outputs)


def test_project_generation_and_output_apis():
    client = app.test_client()
    project_id = "11111111-1111-4111-8111-111111111111"
    payload = {
        "topic": "How Enterprise AI Teams Should Prioritize Use Cases",
        "duration": "60 seconds",
        "content_type": "youtube_shorts",
    }

    generate_res = client.post(f"/api/v1/projects/{project_id}/generate", json=payload)
    assert generate_res.status_code == 200
    generated = generate_res.get_json()
    assert generated["metadata"]["project_id"] == project_id

    list_res = client.get(f"/api/v1/projects/{project_id}/outputs")
    assert list_res.status_code == 200
    items = list_res.get_json()["items"]
    assert any(item["section_name"] == "full_output" for item in items)

    section_res = client.get(f"/api/v1/projects/{project_id}/outputs/final_script")
    assert section_res.status_code == 200
    section = section_res.get_json()
    assert section["section_name"] == "final_script"
    assert section["agent_name"] == "final_script"
    assert section["payload"]


def test_project_list_detail_approval_and_feedback():
    client = app.test_client()
    project_id = "22222222-2222-4222-8222-222222222222"
    payload = {
        "topic": "How Enterprise AI Review Workflows Should Operate",
        "duration": "60 seconds",
        "content_type": "youtube_shorts",
    }

    generate_res = client.post(f"/api/v1/projects/{project_id}/generate", json=payload)
    assert generate_res.status_code == 200

    list_res = client.get("/api/v1/projects")
    assert list_res.status_code == 200
    projects = list_res.get_json()["items"]
    assert any(project["id"] == project_id for project in projects)

    detail_res = client.get(f"/api/v1/projects/{project_id}")
    assert detail_res.status_code == 200
    detail = detail_res.get_json()
    assert detail["id"] == project_id
    assert {gate["gate_name"] for gate in detail["approval_gates"]} == set(APPROVAL_GATES)

    status_res = client.patch(f"/api/v1/projects/{project_id}/status", json={"status": "approved"})
    assert status_res.status_code == 200
    assert status_res.get_json()["status"] == "approved"

    feedback_res = client.post(
        f"/api/v1/projects/{project_id}/feedback",
        json={"section_name": "final_script", "comments": "Tighten the CTA.", "reviewer": "QA"},
    )
    assert feedback_res.status_code == 201
    assert feedback_res.get_json()["comments"] == "Tighten the CTA."

    feedback_list_res = client.get(f"/api/v1/projects/{project_id}/feedback")
    assert feedback_list_res.status_code == 200
    assert len(feedback_list_res.get_json()["items"]) >= 1

    approval_res = client.post(
        f"/api/v1/projects/{project_id}/approvals/script_review",
        json={"status": "approved", "approver": "QA", "decision_notes": "Script approved."},
    )
    assert approval_res.status_code == 200
    assert approval_res.get_json()["status"] == "approved"

    with app.app_context():
        event_types = {
            event.event_type
            for event in WorkflowEvent.query.filter_by(project_id=project_id).all()
        }
        assert "project_status_updated" in event_types
        assert "feedback_created" in event_types
        assert "approval_gate_updated" in event_types


def test_modify_section_versions_output():
    client = app.test_client()
    project_id = "33333333-3333-4333-8333-333333333333"
    payload = {
        "topic": "How Enterprise AI Content Should Be Revised",
        "duration": "60 seconds",
        "content_type": "youtube_shorts",
    }
    generate_res = client.post(f"/api/v1/projects/{project_id}/generate", json=payload)
    assert generate_res.status_code == 200

    with app.app_context():
        original = GeneratedOutput.query.filter_by(
            project_id=project_id,
            section_name="final_script",
            is_latest=True,
        ).first()
        assert original is not None
        original_id = original.id

    modify_res = client.post(
        f"/api/v1/projects/{project_id}/modify-section",
        json={
            "section_name": "final_script",
            "instruction": "make it more conversational and reduce to 45 seconds",
            "preserve_constraints": True,
        },
    )
    assert modify_res.status_code == 200
    modified = modify_res.get_json()
    assert modified["section_name"] == "final_script"
    assert modified["previous_output_id"] == original_id
    assert modified["is_latest"] is True

    with app.app_context():
        versions = GeneratedOutput.query.filter_by(
            project_id=project_id,
            section_name="final_script",
        ).all()
        assert len(versions) == 2
        assert len([version for version in versions if version.is_latest]) == 1
        old_version = db.session.get(GeneratedOutput, original_id)
        assert old_version.is_latest is False
        event = WorkflowEvent.query.filter_by(
            project_id=project_id,
            event_type="section_modified",
        ).first()
        assert event is not None


def test_visual_asset_approval_flow():
    client = app.test_client()
    project_id = "44444444-4444-4444-8444-444444444444"
    payload = {
        "topic": "How Enterprise AI Visual Prompts Should Be Reviewed",
        "duration": "60 seconds",
        "content_type": "youtube_shorts",
    }
    generate_res = client.post(f"/api/v1/projects/{project_id}/generate", json=payload)
    assert generate_res.status_code == 200

    assets_res = client.get(f"/api/v1/projects/{project_id}/visual-assets")
    assert assets_res.status_code == 200
    assets = assets_res.get_json()["items"]
    assert assets
    assert any(asset["asset_type"] == "thumbnail" for asset in assets)
    assert all(asset["status"] == "draft" for asset in assets)

    asset_id = assets[0]["id"]
    approve_res = client.post(f"/api/v1/projects/{project_id}/visual-assets/{asset_id}/approve")
    assert approve_res.status_code == 200
    assert approve_res.get_json()["status"] == "approved_for_generation"

    generate_asset_res = client.post(
        f"/api/v1/projects/{project_id}/visual-assets/{asset_id}/generate",
        json={"provider": "manual", "file_path": "C:/tmp/generated-image.png"},
    )
    assert generate_asset_res.status_code == 200
    generated_asset = generate_asset_res.get_json()
    assert generated_asset["provider"] == "manual"
    assert generated_asset["status"] == "generated"
    assert generated_asset["file_path"] == "C:/tmp/generated-image.png"

    with app.app_context():
        event_types = {
            event.event_type
            for event in WorkflowEvent.query.filter_by(project_id=project_id).all()
        }
        assert "visual_assets_created" in event_types
        assert "visual_asset_approved" in event_types
        assert "visual_asset_generation_requested" in event_types


def test_video_upload_metadata(tmp_path, monkeypatch):
    monkeypatch.setenv("MEDIA_ROOT", str(tmp_path / "media"))
    client = app.test_client()
    project_id = "55555555-5555-4555-8555-555555555555"
    with app.app_context():
        db.session.add(ContentProject(id=project_id, title="Video Phase 1", content_type="youtube_shorts"))
        db.session.commit()

    res = client.post(
        f"/api/v1/projects/{project_id}/videos/upload",
        data={"video": (BytesIO(b"mock video bytes"), "raw-recording.mp4")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 201
    uploaded = res.get_json()
    assert uploaded["project_id"] == project_id
    assert uploaded["status"] == "uploaded"
    assert uploaded["file_path"].endswith(".mp4")
    assert Path(uploaded["file_path"]).exists()

    list_res = client.get(f"/api/v1/projects/{project_id}/videos")
    assert list_res.status_code == 200
    assert any(item["id"] == uploaded["id"] for item in list_res.get_json()["items"])


def test_video_processing_service_with_mock_renderer(tmp_path, monkeypatch):
    monkeypatch.setenv("MEDIA_ROOT", str(tmp_path / "media"))
    client = app.test_client()
    project_id = "66666666-6666-4666-8666-666666666666"
    with app.app_context():
        db.session.add(ContentProject(id=project_id, title="Mock Video Process", content_type="youtube_shorts"))
        db.session.commit()

    upload_res = client.post(
        f"/api/v1/projects/{project_id}/videos/upload",
        data={"video": (BytesIO(b"mock video bytes"), "raw-recording.mp4")},
        content_type="multipart/form-data",
    )
    video_id = upload_res.get_json()["id"]

    from services import video_processing_service

    def fake_render(project_id_arg, video, data):
        final_dir = tmp_path / "media" / "final_videos" / project_id_arg
        final_dir.mkdir(parents=True, exist_ok=True)
        final_path = final_dir / "final.mp4"
        final_path.write_bytes(b"processed video")
        return final_path

    monkeypatch.setattr(video_processing_service, "require_ffmpeg", lambda: None)
    monkeypatch.setattr(video_processing_service, "render_phase_one_video", fake_render)

    process_res = client.post(
        f"/api/v1/projects/{project_id}/videos/{video_id}/process",
        json={"title": "Executive AI Use Case", "script_text": "Hook. Main point. CTA.", "visual_asset_ids": []},
    )
    assert process_res.status_code == 200
    processed = process_res.get_json()
    assert processed["status"] == "processed"
    assert processed["final_file_path"].endswith("final.mp4")

    status_res = client.get(f"/api/v1/projects/{project_id}/videos/{video_id}/status")
    assert status_res.status_code == 200
    assert status_res.get_json()["status"] == "processed"


def test_video_processing_returns_clear_ffmpeg_error(tmp_path, monkeypatch):
    monkeypatch.setenv("MEDIA_ROOT", str(tmp_path / "media"))
    client = app.test_client()
    project_id = "77777777-7777-4777-8777-777777777777"
    with app.app_context():
        db.session.add(ContentProject(id=project_id, title="Missing FFmpeg", content_type="youtube_shorts"))
        db.session.commit()

    upload_res = client.post(
        f"/api/v1/projects/{project_id}/videos/upload",
        data={"video": (BytesIO(b"mock video bytes"), "raw-recording.mp4")},
        content_type="multipart/form-data",
    )
    video_id = upload_res.get_json()["id"]

    from services import video_processing_service

    def missing_ffmpeg():
        raise video_processing_service.FFmpegMissingError("FFmpeg is not installed or not on PATH.")

    monkeypatch.setattr(video_processing_service, "require_ffmpeg", missing_ffmpeg)

    process_res = client.post(
        f"/api/v1/projects/{project_id}/videos/{video_id}/process",
        json={"script_text": "This should fail before rendering."},
    )
    assert process_res.status_code == 503
    body = process_res.get_json()
    assert body["error"]["code"] == "ffmpeg_missing"
    assert "FFmpeg" in body["error"]["message"]


def test_document_generation_path_and_db_record(tmp_path, monkeypatch):
    monkeypatch.setenv("MEDIA_ROOT", str(tmp_path / "media"))
    client = app.test_client()
    project_id = "88888888-8888-4888-8888-888888888888"
    with app.app_context():
        db.session.add(ContentProject(id=project_id, title="Document Generator", content_type="youtube_shorts"))
        db.session.add(
            GeneratedOutput(
                id="doc-output-final",
                topic_id="88888888-8888-4888-8888-888888888889",
                project_id=project_id,
                section_name="final_script",
                agent_name="final_script",
                topic="Document Generator",
                content_type="youtube_shorts",
                payload={"script": "Hook. Explain the scorecard. Close with CTA.", "recording_notes": ["Use calm authority."]},
            )
        )
        db.session.add(
            GeneratedOutput(
                id="doc-output-linkedin",
                topic_id="88888888-8888-4888-8888-888888888889",
                project_id=project_id,
                section_name="linkedin",
                agent_name="linkedin",
                topic="Document Generator",
                content_type="youtube_shorts",
                payload={
                    "post": "Use this scorecard to rank AI ideas.",
                    "carousel_idea": [{"title": "Score AI Ideas", "content": "Start with business value."}],
                },
            )
        )
        db.session.commit()

    pdf_res = client.post(
        f"/api/v1/projects/{project_id}/documents/generate",
        json={"document_type": "ai_use_case_scorecard_pdf"},
    )
    assert pdf_res.status_code == 201
    pdf_doc = pdf_res.get_json()
    assert pdf_doc["format"] == "pdf"
    assert Path(pdf_doc["file_path"]).exists()

    xlsx_res = client.post(
        f"/api/v1/projects/{project_id}/documents/generate",
        json={"document_type": "checklist_excel"},
    )
    assert xlsx_res.status_code == 201
    xlsx_doc = xlsx_res.get_json()
    assert xlsx_doc["format"] == "xlsx"
    assert Path(xlsx_doc["file_path"]).exists()

    list_res = client.get(f"/api/v1/projects/{project_id}/documents")
    assert list_res.status_code == 200
    assert len(list_res.get_json()["items"]) == 2

    with app.app_context():
        records = DocumentAsset.query.filter_by(project_id=project_id).all()
        assert len(records) == 2
        assert {record.document_type for record in records} == {"ai_use_case_scorecard_pdf", "checklist_excel"}


def test_brand_memory_json_fallback(monkeypatch, tmp_path):
    from services import brand_service, visual_brand_service

    brand_seed = tmp_path / "brand_memory.json"
    visual_seed = tmp_path / "visual_brand.json"
    brand_seed.write_text('{"creator_name":"Fallback Creator","brand_positioning":"Fallback Position","signature_concepts":["Seed line"]}', encoding="utf-8")
    visual_seed.write_text('{"visual_identity":"Fallback Visual","primary_colors":["navy"]}', encoding="utf-8")
    monkeypatch.setattr(brand_service, "BRAND_MEMORY_PATH", brand_seed)
    monkeypatch.setattr(brand_service, "LEGACY_BRAND_MEMORY_PATH", tmp_path / "missing_brand.json")
    monkeypatch.setattr(visual_brand_service, "VISUAL_BRAND_MEMORY_PATH", visual_seed)
    monkeypatch.setattr(visual_brand_service, "LEGACY_VISUAL_BRAND_MEMORY_PATH", tmp_path / "missing_visual.json")

    with app.app_context():
        BrandAsset.query.delete()
        BrandProfile.query.delete()
        db.session.commit()
        assert brand_service.load_brand_memory()["creator_name"] == "Fallback Creator"
        assert visual_brand_service.load_visual_brand_memory()["visual_identity"] == "Fallback Visual"


def test_brand_profile_api_and_asset_upload(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    client = app.test_client()

    with app.app_context():
        BrandAsset.query.delete()
        BrandProfile.query.delete()
        db.session.commit()

    fallback_res = client.get("/api/v1/brand/profile")
    assert fallback_res.status_code == 200
    assert fallback_res.get_json()["source"] == "json_seed"

    update_res = client.put(
        "/api/v1/brand/profile",
        json={
            "creator_name": "Sourav Ghosh",
            "brand_positioning": "Enterprise AI Insider",
            "preferred_tone": "Calm authority",
            "signature_concepts": ["Owner, KPI, baseline, 90-day target"],
            "visual_brand": {"visual_identity": "DB visual brand", "primary_colors": ["teal"]},
        },
    )
    assert update_res.status_code == 200
    assert update_res.get_json()["profile_payload"]["signature_concepts"]

    from services.visual_brand_service import load_visual_brand_memory

    with app.app_context():
        assert load_visual_brand_memory()["visual_identity"] == "DB visual brand"

    upload_res = client.post(
        "/api/v1/brand/assets/upload",
        data={"asset_type": "watermark", "asset": (BytesIO(b"png-bytes"), "watermark.png")},
        content_type="multipart/form-data",
    )
    assert upload_res.status_code == 201
    asset = upload_res.get_json()
    assert asset["asset_type"] == "watermark"
    assert Path(asset["uri"]).exists()

    list_res = client.get("/api/v1/brand/assets")
    assert list_res.status_code == 200
    assert any(item["asset_type"] == "watermark" for item in list_res.get_json()["items"])


def test_project_workflow_valid_transition_creates_event():
    client = app.test_client()
    project_id = "99999999-9999-4999-8999-999999999991"
    with app.app_context():
        db.session.add(ContentProject(id=project_id, title="Workflow Valid", content_type="youtube_shorts", status="topic_created"))
        db.session.commit()

    res = client.post(
        f"/api/v1/projects/{project_id}/transition",
        json={"target_stage": "content_generated", "actor": "QA"},
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "content_generated"
    assert any(item["stage"] == "content_generated" and item["status"] == "current" for item in data["workflow_progress"])

    with app.app_context():
        event = WorkflowEvent.query.filter_by(project_id=project_id, event_type="workflow_transition").first()
        assert event is not None
        assert event.payload["previous_stage"] == "topic_created"
        assert event.payload["target_stage"] == "content_generated"


def test_project_workflow_invalid_transition_is_rejected():
    client = app.test_client()
    project_id = "99999999-9999-4999-8999-999999999992"
    with app.app_context():
        db.session.add(ContentProject(id=project_id, title="Workflow Invalid", content_type="youtube_shorts", status="topic_created"))
        db.session.commit()

    res = client.post(
        f"/api/v1/projects/{project_id}/transition",
        json={"target_stage": "final_video_ready", "actor": "QA"},
    )
    assert res.status_code == 409
    assert "Invalid transition" in res.get_json()["error"]["message"]

    with app.app_context():
        project = db.session.get(ContentProject, project_id)
        assert project.status == "topic_created"


def test_versioned_generate_and_json_export_listing(tmp_path, monkeypatch):
    monkeypatch.setattr("services.storage_service.DATA_DIR", str(tmp_path))
    (tmp_path / "broken.json").write_text("{not valid json", encoding="utf-8")
    client = app.test_client()
    payload = {
        "topic": "Versioned API Production Check",
        "duration": "60 seconds",
        "content_type": "youtube_shorts",
    }

    res = client.post("/api/v1/generate-content", json=payload)
    assert res.status_code == 200
    data = res.get_json()
    assert data["metadata"]["project_id"]

    exports = client.get("/api/v1/content")
    assert exports.status_code == 200
    assert "items" in exports.get_json()


def test_error_response_envelope():
    client = app.test_client()
    res = client.get("/api/v1/projects/not-a-uuid")
    assert res.status_code == 400
    error = res.get_json()["error"]
    assert error["code"] == "invalid_uuid"
    assert error["request_id"]
