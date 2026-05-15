import uuid
from flask import Flask, g, request, jsonify, send_file
from flask_cors import CORS
from sqlalchemy import text

from pydantic import ValidationError

from config.settings import load_settings
from extensions import db
from graph.content_graph import build_graph
from models.content_model import ContentRequest
import models
from services.storage_service import get_content, list_content
from services.generation_persistence_service import (
    generate_for_project,
    get_project_output_section,
    list_project_outputs,
)
from services.content_modification_service import modify_project_section
from services.review_approval_service import (
    create_feedback,
    get_project,
    list_feedback,
    list_projects,
    update_approval_gate,
    update_project_status,
)
from services.visual_asset_service import (
    approve_visual_asset,
    generate_visual_asset,
    list_visual_assets,
)
from services.video_processing_service import (
    FFmpegMissingError,
    get_download_path,
    get_project_video_status,
    list_project_videos,
    process_project_video,
    upload_project_video,
)
from services.document_generation_service import (
    generate_project_document,
    get_document_download_path,
    list_project_documents,
)
from services.brand_service import (
    get_brand_profile,
    list_brand_assets,
    upload_brand_asset,
    upsert_brand_profile,
)
from services.workflow_status_service import (
    InvalidWorkflowTransition,
    transition_project,
    workflow_constants,
)
from services.logging_service import configure_logging

app = Flask(__name__)
settings = load_settings()
app.config["SQLALCHEMY_DATABASE_URI"] = settings.database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = settings.sqlalchemy_track_modifications
db.init_app(app)
logger = configure_logging(app)

CORS(
    app,
    resources={r"/*": {"origins": ["http://localhost:3000", "http://127.0.0.1:3000"]}},
    supports_credentials=True
)

graph = build_graph()


def error_response(message: str, status_code: int, code: str = "error", details=None):
    payload = {
        "error": {
            "code": code,
            "message": message,
            "request_id": g.get("request_id", ""),
        }
    }
    if details is not None:
        payload["error"]["details"] = details
    return jsonify(payload), status_code


def is_valid_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
        return True
    except ValueError:
        return False


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy", "service": "enterprise-ai-content-factory-v2"})


@app.route("/api/v1/health/db", methods=["GET"])
def database_health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "healthy", "database": "reachable"}), 200
    except Exception as exc:
        logger.exception("database_health_failed")
        return error_response("Database is unreachable", 503, "database_unreachable", str(exc))


@app.route("/api/v1/brand/profile", methods=["GET"])
def read_brand_profile():
    return jsonify(get_brand_profile()), 200


@app.route("/api/v1/brand/profile", methods=["PUT"])
def update_brand_profile():
    try:
        profile = upsert_brand_profile(request.get_json() or {})
    except Exception as exc:
        db.session.rollback()
        logger.exception("brand_profile_update_failed")
        return error_response("Brand profile update failed", 500, "brand_profile_update_failed", str(exc))
    return jsonify(profile), 200


@app.route("/api/v1/brand/assets/upload", methods=["POST"])
def upload_brand_asset_route():
    try:
        asset = upload_brand_asset(
            file=request.files.get("asset"),
            asset_type=request.form.get("asset_type", ""),
            name=request.form.get("name"),
        )
    except ValueError as exc:
        return error_response(str(exc), 400, "invalid_brand_asset")
    except Exception as exc:
        db.session.rollback()
        logger.exception("brand_asset_upload_failed")
        return error_response("Brand asset upload failed", 500, "brand_asset_upload_failed", str(exc))
    return jsonify(asset), 201


@app.route("/api/v1/brand/assets", methods=["GET"])
def read_brand_assets():
    return jsonify({"items": list_brand_assets(request.args.get("asset_type"))}), 200


@app.errorhandler(404)
def handle_not_found(_exc):
    return error_response("Route not found", 404, "route_not_found")


@app.errorhandler(405)
def handle_method_not_allowed(_exc):
    return error_response("Method not allowed", 405, "method_not_allowed")


@app.errorhandler(500)
def handle_internal_server_error(exc):
    logger.exception("unhandled_server_error")
    return error_response("Internal server error", 500, "internal_server_error", str(exc))


@app.route("/generate-content", methods=["POST", "OPTIONS"])
@app.route("/api/v1/generate-content", methods=["POST", "OPTIONS"])
def generate_content():

    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200
    try:
        req = ContentRequest(**(request.get_json() or {}))
    except ValidationError as e:
        return error_response("Invalid payload", 400, "invalid_payload", e.errors())

    try:
        return jsonify(generate_for_project(req)), 200
    except Exception as exc:
        db.session.rollback()
        logger.exception("generation_failed")
        return error_response("Generation failed", 500, "generation_failed", str(exc))


@app.route("/api/v1/projects/<project_id>/generate", methods=["POST"])
def generate_project_content(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")

    try:
        req = ContentRequest(**(request.get_json() or {}))
    except ValidationError as e:
        return error_response("Invalid payload", 400, "invalid_payload", e.errors())

    try:
        return jsonify(generate_for_project(req, project_id=project_id)), 200
    except Exception as exc:
        db.session.rollback()
        logger.exception("project_generation_failed")
        return error_response("Generation failed", 500, "generation_failed", str(exc))


@app.route("/api/v1/projects", methods=["GET"])
def read_projects():
    return jsonify({"items": list_projects()}), 200


@app.route("/api/v1/workflow/constants", methods=["GET"])
def read_workflow_constants():
    return jsonify(workflow_constants()), 200


@app.route("/api/v1/projects/<project_id>", methods=["GET"])
def read_project(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    project = get_project(project_id)
    if not project:
        return error_response(f"No project found for project_id={project_id}", 404, "project_not_found")
    return jsonify(project), 200


@app.route("/api/v1/projects/<project_id>/status", methods=["PATCH"])
def patch_project_status(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    data = request.get_json() or {}
    status = data.get("status")
    if not status:
        return error_response("status is required", 400, "missing_status")
    project = update_project_status(project_id, status)
    if not project:
        return error_response(f"No project found for project_id={project_id}", 404, "project_not_found")
    return jsonify(project), 200


@app.route("/api/v1/projects/<project_id>/transition", methods=["POST"])
def transition_project_workflow(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    data = request.get_json() or {}
    target_stage = data.get("target_stage") or data.get("stage")
    if not target_stage:
        return error_response("target_stage is required", 400, "missing_target_stage")
    try:
        project = transition_project(
            project_id=project_id,
            target_stage=target_stage,
            actor=data.get("actor") or data.get("approver") or "api",
            payload=data.get("payload") or {},
        )
    except InvalidWorkflowTransition as exc:
        return error_response(str(exc), 409, "invalid_workflow_transition")
    except Exception as exc:
        db.session.rollback()
        logger.exception("workflow_transition_failed")
        return error_response("Workflow transition failed", 500, "workflow_transition_failed", str(exc))
    if not project:
        return error_response(f"No project found for project_id={project_id}", 404, "project_not_found")
    return jsonify(project), 200


@app.route("/api/v1/projects/<project_id>/feedback", methods=["POST"])
def create_project_feedback(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    feedback = create_feedback(project_id, request.get_json() or {})
    if not feedback:
        return error_response(f"No project found for project_id={project_id}", 404, "project_not_found")
    return jsonify(feedback), 201


@app.route("/api/v1/projects/<project_id>/feedback", methods=["GET"])
def read_project_feedback(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    return jsonify({"items": list_feedback(project_id)}), 200


@app.route("/api/v1/projects/<project_id>/approvals/<gate_name>", methods=["POST"])
def approve_project_gate(project_id: str, gate_name: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    gate = update_approval_gate(project_id, gate_name, request.get_json() or {})
    if not gate:
        return error_response(f"No approval gate found for project_id={project_id}, gate_name={gate_name}", 404, "approval_gate_not_found")
    return jsonify(gate), 200


@app.route("/api/v1/projects/<project_id>/modify-section", methods=["POST"])
def modify_project_output_section(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    try:
        result = modify_project_section(project_id, request.get_json() or {})
    except ValueError as exc:
        return error_response(str(exc), 400, "invalid_modify_request")
    except LookupError as exc:
        return error_response(str(exc), 404, "section_not_found")
    except Exception as exc:
        db.session.rollback()
        logger.exception("section_modification_failed")
        return error_response("Section modification failed", 500, "section_modification_failed", str(exc))
    if not result:
        return error_response(f"No project found for project_id={project_id}", 404, "project_not_found")
    return jsonify(result), 200


@app.route("/api/v1/projects/<project_id>/outputs", methods=["GET"])
def read_project_outputs(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    return jsonify({"items": list_project_outputs(project_id)}), 200


@app.route("/api/v1/projects/<project_id>/outputs/<section_name>", methods=["GET"])
def read_project_output_section(project_id: str, section_name: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    output = get_project_output_section(project_id, section_name)
    if not output:
        return error_response(f"No output found for project_id={project_id}, section_name={section_name}", 404, "output_not_found")
    return jsonify(output), 200


@app.route("/api/v1/projects/<project_id>/visual-assets", methods=["GET"])
def read_visual_assets(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    return jsonify({"items": list_visual_assets(project_id)}), 200


@app.route("/api/v1/projects/<project_id>/visual-assets/<visual_asset_id>/approve", methods=["POST"])
def approve_project_visual_asset(project_id: str, visual_asset_id: str):
    if not is_valid_uuid(project_id) or not is_valid_uuid(visual_asset_id):
        return error_response("Invalid UUID.", 400, "invalid_uuid")
    asset = approve_visual_asset(project_id, visual_asset_id)
    if not asset:
        return error_response("Visual asset not found", 404, "visual_asset_not_found")
    return jsonify(asset), 200


@app.route("/api/v1/projects/<project_id>/visual-assets/<visual_asset_id>/generate", methods=["POST"])
def generate_project_visual_asset(project_id: str, visual_asset_id: str):
    if not is_valid_uuid(project_id) or not is_valid_uuid(visual_asset_id):
        return error_response("Invalid UUID.", 400, "invalid_uuid")
    asset = generate_visual_asset(project_id, visual_asset_id, request.get_json() or {})
    if not asset:
        return error_response("Visual asset not found", 404, "visual_asset_not_found")
    return jsonify(asset), 200


@app.route("/api/v1/projects/<project_id>/videos/upload", methods=["POST"])
def upload_video(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    try:
        video = upload_project_video(project_id, request.files.get("video"))
    except ValueError as exc:
        return error_response(str(exc), 400, "invalid_video_upload")
    except LookupError as exc:
        return error_response(str(exc), 404, "project_not_found")
    except Exception as exc:
        db.session.rollback()
        logger.exception("video_upload_failed")
        return error_response("Video upload failed", 500, "video_upload_failed", str(exc))
    return jsonify(video), 201


@app.route("/api/v1/projects/<project_id>/videos", methods=["GET"])
def read_project_videos(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    return jsonify({"items": list_project_videos(project_id)}), 200


@app.route("/api/v1/projects/<project_id>/videos/<video_id>/process", methods=["POST"])
def process_video(project_id: str, video_id: str):
    if not is_valid_uuid(project_id) or not is_valid_uuid(video_id):
        return error_response("Invalid UUID.", 400, "invalid_uuid")
    try:
        video = process_project_video(project_id, video_id, request.get_json() or {})
    except FFmpegMissingError as exc:
        return error_response(str(exc), 503, "ffmpeg_missing")
    except Exception as exc:
        logger.exception("video_processing_failed")
        return error_response("Video processing failed", 500, "video_processing_failed", str(exc))
    if not video:
        return error_response("Video asset not found", 404, "video_asset_not_found")
    return jsonify(video), 200


@app.route("/api/v1/projects/<project_id>/videos/<video_id>/status", methods=["GET"])
def read_video_status(project_id: str, video_id: str):
    if not is_valid_uuid(project_id) or not is_valid_uuid(video_id):
        return error_response("Invalid UUID.", 400, "invalid_uuid")
    video = get_project_video_status(project_id, video_id)
    if not video:
        return error_response("Video asset not found", 404, "video_asset_not_found")
    return jsonify(video), 200


@app.route("/api/v1/projects/<project_id>/videos/<video_id>/download", methods=["GET"])
def download_video(project_id: str, video_id: str):
    if not is_valid_uuid(project_id) or not is_valid_uuid(video_id):
        return error_response("Invalid UUID.", 400, "invalid_uuid")
    path = get_download_path(project_id, video_id)
    if not path:
        return error_response("Processed video file not found", 404, "video_file_not_found")
    return send_file(path, as_attachment=True, download_name=path.name, mimetype="video/mp4")


@app.route("/api/v1/projects/<project_id>/documents/generate", methods=["POST"])
def generate_document(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    try:
        document = generate_project_document(project_id, request.get_json() or {})
    except ValueError as exc:
        return error_response(str(exc), 400, "invalid_document_request")
    except LookupError as exc:
        return error_response(str(exc), 404, "document_source_not_found")
    except Exception as exc:
        db.session.rollback()
        logger.exception("document_generation_failed")
        return error_response("Document generation failed", 500, "document_generation_failed", str(exc))
    return jsonify(document), 201


@app.route("/api/v1/projects/<project_id>/documents", methods=["GET"])
def read_project_documents(project_id: str):
    if not is_valid_uuid(project_id):
        return error_response("Invalid project_id. Expected UUID.", 400, "invalid_uuid")
    return jsonify({"items": list_project_documents(project_id)}), 200


@app.route("/api/v1/projects/<project_id>/documents/<document_id>/download", methods=["GET"])
def download_document(project_id: str, document_id: str):
    if not is_valid_uuid(project_id) or not is_valid_uuid(document_id):
        return error_response("Invalid UUID.", 400, "invalid_uuid")
    path = get_document_download_path(project_id, document_id)
    if not path:
        return error_response("Document file not found", 404, "document_file_not_found")
    mimetype = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if path.suffix == ".xlsx" else "application/pdf"
    return send_file(path, as_attachment=request.args.get("preview") != "1", download_name=path.name, mimetype=mimetype)


@app.route("/content/<topic_id>", methods=["GET"])
@app.route("/api/v1/content/<topic_id>", methods=["GET"])
def read_content(topic_id: str):
    try:
        return jsonify(get_content(topic_id)), 200
    except FileNotFoundError as e:
        return error_response(str(e), 404, "json_export_not_found")


@app.route("/content", methods=["GET"])
@app.route("/api/v1/content", methods=["GET"])
def list_generated_content():
    return jsonify({"items": list_content()}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
