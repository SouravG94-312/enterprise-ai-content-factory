import os
import shutil
import uuid
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import desc
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from extensions import db
from models import BrandAsset, ContentProject, GeneratedOutput, VideoAsset, VisualAsset
from services.generation_persistence_service import record_workflow_event

VIDEO_STATUSES = {"uploaded", "processing", "processed", "failed"}
SUPPORTED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".avi", ".webm"}


class VideoProcessingError(Exception):
    pass


class FFmpegMissingError(VideoProcessingError):
    pass


def media_root() -> Path:
    return Path(os.getenv("MEDIA_ROOT", "media")).resolve()


def project_media_dirs(project_id: str) -> Dict[str, Path]:
    root = media_root()
    dirs = {
        "raw_videos": root / "raw_videos" / project_id,
        "generated_images": root / "generated_images" / project_id,
        "thumbnails": root / "thumbnails" / project_id,
        "final_videos": root / "final_videos" / project_id,
    }
    for folder in dirs.values():
        folder.mkdir(parents=True, exist_ok=True)
    return dirs


def upload_project_video(project_id: str, file: FileStorage) -> Dict[str, Any]:
    project = db.session.get(ContentProject, project_id)
    if not project:
        raise LookupError(f"No project found for project_id={project_id}")
    if not file or not file.filename:
        raise ValueError("video file is required")

    filename = secure_filename(file.filename)
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_VIDEO_EXTENSIONS:
        raise ValueError("Unsupported video format. Upload mp4, mov, m4v, avi, or webm.")

    folders = project_media_dirs(project_id)
    video_id = str(uuid.uuid4())
    stored_name = f"{video_id}_{filename}"
    raw_path = folders["raw_videos"] / stored_name
    file.save(raw_path)

    asset = VideoAsset(
        id=video_id,
        project_id=project_id,
        title=Path(filename).stem,
        uri=str(raw_path),
        file_path=str(raw_path),
        format=suffix.lstrip("."),
        status="uploaded",
        metadata_json={"original_filename": file.filename},
    )
    db.session.add(asset)
    record_workflow_event(
        project_id=project_id,
        topic_id="",
        event_type="video_uploaded",
        agent_name="video_processing_service",
        status="completed",
        payload={"video_id": video_id, "file_path": str(raw_path)},
    )
    db.session.commit()
    return serialize_video_asset(asset)


def list_project_videos(project_id: str) -> List[Dict[str, Any]]:
    videos = (
        VideoAsset.query.filter_by(project_id=project_id)
        .order_by(desc(VideoAsset.created_at))
        .all()
    )
    return [serialize_video_asset(video) for video in videos]


def get_project_video(project_id: str, video_id: str) -> VideoAsset | None:
    return VideoAsset.query.filter_by(project_id=project_id, id=video_id).first()


def get_project_video_status(project_id: str, video_id: str) -> Dict[str, Any] | None:
    video = get_project_video(project_id, video_id)
    return serialize_video_asset(video) if video else None


def get_download_path(project_id: str, video_id: str) -> Path | None:
    video = get_project_video(project_id, video_id)
    if not video or not video.final_file_path:
        return None
    path = Path(video.final_file_path)
    return path if path.exists() else None


def process_project_video(project_id: str, video_id: str, data: Dict[str, Any]) -> Dict[str, Any] | None:
    video = get_project_video(project_id, video_id)
    if not video:
        return None

    try:
        require_ffmpeg()
        video.status = "processing"
        db.session.commit()
        final_path = render_phase_one_video(project_id, video, data)
        video.final_file_path = str(final_path)
        video.uri = str(final_path)
        video.status = "processed"
        video.metadata_json = {
            **(video.metadata_json or {}),
            "processing": {
                "title": data.get("title"),
                "lower_third_cta": data.get("lower_third_cta"),
                "visual_asset_ids": data.get("visual_asset_ids") or [],
            },
        }
        record_workflow_event(
            project_id=project_id,
            topic_id="",
            event_type="video_processed",
            agent_name="video_processing_service",
            status="completed",
            payload={"video_id": video_id, "final_file_path": str(final_path)},
        )
        db.session.commit()
        return serialize_video_asset(video)
    except FFmpegMissingError:
        db.session.rollback()
        video.status = "failed"
        video.metadata_json = {**(video.metadata_json or {}), "error": "FFmpeg is not installed or not on PATH."}
        record_workflow_event(
            project_id=project_id,
            topic_id="",
            event_type="video_processing_failed",
            agent_name="video_processing_service",
            status="failed",
            payload={"video_id": video_id, "error": video.metadata_json["error"]},
        )
        db.session.commit()
        raise
    except Exception as exc:
        db.session.rollback()
        video.status = "failed"
        video.metadata_json = {**(video.metadata_json or {}), "error": str(exc)}
        record_workflow_event(
            project_id=project_id,
            topic_id="",
            event_type="video_processing_failed",
            agent_name="video_processing_service",
            status="failed",
            payload={"video_id": video_id, "error": str(exc)},
        )
        db.session.commit()
        raise


def require_ffmpeg() -> None:
    if not shutil.which("ffmpeg"):
        raise FFmpegMissingError("FFmpeg is not installed or not on PATH.")


def render_phase_one_video(project_id: str, video: VideoAsset, data: Dict[str, Any]) -> Path:
    from moviepy import CompositeVideoClip, ImageClip, VideoFileClip

    raw_path = Path(video.file_path or video.uri or "")
    if not raw_path.exists():
        raise VideoProcessingError("Uploaded video file is missing from disk.")

    folders = project_media_dirs(project_id)
    output_path = folders["final_videos"] / f"{video.id}_phase1.mp4"

    clip = VideoFileClip(str(raw_path))
    overlays = []
    width, height = clip.size

    title = data.get("title") or video.title
    if title:
        overlays.append(
            ImageClip(str(make_text_overlay(project_id, title, width, 120, "title")))
            .with_duration(min(5, clip.duration))
            .with_position(("center", 30))
        )

    cta = data.get("lower_third_cta") or "Follow for enterprise AI playbooks"
    overlays.append(
        ImageClip(str(make_text_overlay(project_id, cta, width, 96, "lower_third")))
        .with_start(max(0, clip.duration - 7))
        .with_duration(min(7, clip.duration))
        .with_position(("center", height - 140))
    )

    script_text = data.get("script_text") or latest_script_text(project_id)
    if script_text:
        for subtitle in subtitle_overlays(project_id, script_text, width, clip.duration):
            overlays.append(ImageClip(str(subtitle["path"])).with_start(subtitle["start"]).with_duration(subtitle["duration"]).with_position(("center", height - 230)))

    watermark = active_watermark_path()
    if watermark and watermark.exists():
        overlays.append(
            ImageClip(str(watermark))
            .resized(width=max(80, int(width * 0.14)))
            .with_opacity(0.7)
            .with_duration(clip.duration)
            .with_position((width - max(120, int(width * 0.18)), 30))
        )

    for item in selected_visual_image_overlays(project_id, data, width, height, clip.duration):
        overlays.append(item)

    final = CompositeVideoClip([clip, *overlays])
    final.write_videofile(
        str(output_path),
        codec="libx264",
        audio_codec="aac",
        fps=clip.fps or 24,
        logger=None,
    )
    final.close()
    clip.close()
    return output_path


def make_text_overlay(project_id: str, text: str, width: int, height: int, name: str) -> Path:
    folder = project_media_dirs(project_id)["generated_images"]
    path = folder / f"{name}_{uuid.uuid4().hex}.png"
    image = Image.new("RGBA", (width, height), (15, 23, 42, 178))
    draw = ImageDraw.Draw(image)
    font = load_font(42 if name == "title" else 34)
    wrapped = wrap_text(text, font, max(12, width - 96))
    _, _, text_width, text_height = draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=8)
    draw.multiline_text(((width - text_width) / 2, (height - text_height) / 2), wrapped, font=font, fill=(255, 255, 255, 255), spacing=8)
    image.save(path)
    return path


def load_font(size: int):
    for candidate in ["arial.ttf", "C:/Windows/Fonts/arial.ttf", "DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def wrap_text(text: str, font, max_width: int) -> str:
    words = text.split()
    lines: List[str] = []
    current = ""
    probe = Image.new("RGBA", (1, 1))
    draw = ImageDraw.Draw(probe)
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return "\n".join(lines[:3])


def subtitle_overlays(project_id: str, script_text: str, width: int, duration: float) -> List[Dict[str, Any]]:
    chunks = [chunk.strip() for chunk in script_text.replace("\n", " ").split(".") if chunk.strip()]
    chunks = chunks[: max(1, min(8, int(duration // 4) or 1))]
    if not chunks:
        return []
    slot = max(2.5, min(5.0, duration / len(chunks)))
    return [
        {
            "path": make_text_overlay(project_id, chunk, width, 88, f"subtitle_{index}"),
            "start": min(duration - 1, index * slot),
            "duration": min(slot, max(1, duration - index * slot)),
        }
        for index, chunk in enumerate(chunks)
    ]


def active_watermark_path() -> Path | None:
    asset = (
        BrandAsset.query.filter(BrandAsset.asset_type.in_(["watermark", "logo"]))
        .order_by(desc(BrandAsset.created_at))
        .first()
    )
    if not asset or not asset.uri:
        return None
    path = Path(asset.uri)
    return path if path.exists() else None


def selected_visual_image_overlays(project_id: str, data: Dict[str, Any], width: int, height: int, duration: float):
    from moviepy import ImageClip

    selected = data.get("visual_asset_ids") or []
    timestamp_map = data.get("visual_timestamps") or {}
    if not selected:
        selected = [
            asset.id
            for asset in VisualAsset.query.filter_by(project_id=project_id, status="generated").all()
            if asset.file_path
        ]
    overlays = []
    for index, asset_id in enumerate(selected):
        asset = VisualAsset.query.filter_by(project_id=project_id, id=asset_id).first()
        if not asset or asset.status not in {"generated", "approved_for_generation"} or not asset.file_path:
            continue
        image_path = Path(asset.file_path)
        if not image_path.exists():
            continue
        start = float(timestamp_map.get(asset_id, 4 + index * 6))
        if start >= duration:
            continue
        overlays.append(
            ImageClip(str(image_path))
            .resized(width=int(width * 0.36))
            .with_start(start)
            .with_duration(min(4, duration - start))
            .with_position((width - int(width * 0.4), int(height * 0.22)))
        )
    return overlays


def latest_script_text(project_id: str) -> str | None:
    output = (
        GeneratedOutput.query.filter_by(project_id=project_id, section_name="final_script", is_latest=True)
        .order_by(desc(GeneratedOutput.created_at))
        .first()
    )
    if not output:
        return None
    script_payload = output.payload or {}
    if isinstance(script_payload.get("final_script"), dict):
        return script_payload["final_script"].get("script")
    return script_payload.get("script")


def serialize_video_asset(video: VideoAsset) -> Dict[str, Any]:
    return {
        "id": str(video.id),
        "project_id": str(video.project_id) if video.project_id else None,
        "generated_output_id": str(video.generated_output_id) if video.generated_output_id else None,
        "title": video.title,
        "uri": video.uri,
        "file_path": video.file_path,
        "final_file_path": video.final_file_path,
        "duration_seconds": video.duration_seconds,
        "format": video.format,
        "status": video.status,
        "metadata": video.metadata_json,
        "created_at": video.created_at.isoformat() if video.created_at else None,
        "updated_at": video.updated_at.isoformat() if video.updated_at else None,
    }
