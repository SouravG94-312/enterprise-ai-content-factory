import os
import uuid
from typing import Any, Dict, List

from sqlalchemy import desc

from extensions import db
from models import VisualAsset
from services.generation_persistence_service import record_workflow_event

VISUAL_ASSET_STATUSES = {"draft", "approved_for_generation", "generated", "rejected"}


def materialize_visual_assets(project_id: str, topic_id: str, final_output: Dict[str, Any]) -> List[VisualAsset]:
    assets = []
    image_assets = final_output.get("image_prompts", {}).get("visual_assets", []) or []
    for index, asset in enumerate(image_assets, start=1):
        assets.append(
            VisualAsset(
                id=str(uuid.uuid4()),
                project_id=project_id,
                asset_name=asset.get("asset_name") or f"visual_asset_{index}",
                asset_type=asset.get("asset_type") or "image_prompt",
                prompt=asset.get("generation_prompt"),
                negative_prompt=asset.get("negative_prompt"),
                provider="manual",
                status="draft",
                metadata_json={**asset, "topic_id": topic_id},
            )
        )

    thumbnail = final_output.get("thumbnail") or {}
    thumbnail_texts = [thumbnail.get("thumbnail_text"), *(thumbnail.get("alternate_texts") or [])]
    if final_output.get("include_thumbnail", True) and not any(thumbnail_texts):
        thumbnail_texts = [f"Thumbnail for {final_output.get('topic', 'generated content')}"]
    for index, text in enumerate([item for item in thumbnail_texts if item], start=1):
        assets.append(
            VisualAsset(
                id=str(uuid.uuid4()),
                project_id=project_id,
                asset_name=f"Thumbnail Concept {index}",
                asset_type="thumbnail",
                prompt=thumbnail.get("visual_hook") or text,
                negative_prompt=None,
                provider="manual",
                status="draft",
                metadata_json={**thumbnail, "thumbnail_text": text, "topic_id": topic_id},
            )
        )

    for asset in assets:
        db.session.add(asset)

    if assets:
        record_workflow_event(
            project_id=project_id,
            topic_id=topic_id,
            event_type="visual_assets_created",
            agent_name="visual_asset_service",
            status="completed",
            payload={"asset_count": len(assets)},
        )
    return assets


def list_visual_assets(project_id: str) -> List[Dict[str, Any]]:
    assets = (
        VisualAsset.query.filter_by(project_id=project_id)
        .order_by(desc(VisualAsset.created_at))
        .all()
    )
    return [serialize_visual_asset(asset) for asset in assets]


def approve_visual_asset(project_id: str, visual_asset_id: str) -> Dict[str, Any] | None:
    asset = get_visual_asset(project_id, visual_asset_id)
    if not asset:
        return None
    asset.status = "approved_for_generation"
    record_workflow_event(
        project_id=project_id,
        topic_id=asset.metadata_json.get("topic_id"),
        event_type="visual_asset_approved",
        agent_name="visual_asset_service",
        status="completed",
        payload={"visual_asset_id": visual_asset_id, "asset_type": asset.asset_type},
    )
    db.session.commit()
    return serialize_visual_asset(asset)


def generate_visual_asset(project_id: str, visual_asset_id: str, data: Dict[str, Any]) -> Dict[str, Any] | None:
    asset = get_visual_asset(project_id, visual_asset_id)
    if not asset:
        return None

    provider = data.get("provider") or "manual"
    file_path = data.get("file_path")
    asset.provider = provider

    if provider == "manual":
        asset.status = "generated" if file_path else "approved_for_generation"
        if file_path:
            asset.file_path = file_path
            asset.uri = file_path
    elif provider == "openai" and os.getenv("OPENAI_API_KEY"):
        # Automatic OpenAI image generation can be attached here later without changing API shape.
        asset.status = "approved_for_generation"
    else:
        asset.status = "approved_for_generation"

    record_workflow_event(
        project_id=project_id,
        topic_id=asset.metadata_json.get("topic_id"),
        event_type="visual_asset_generation_requested",
        agent_name="visual_asset_service",
        status="completed",
        payload={
            "visual_asset_id": visual_asset_id,
            "provider": provider,
            "file_path": file_path,
            "status": asset.status,
        },
    )
    db.session.commit()
    return serialize_visual_asset(asset)


def get_visual_asset(project_id: str, visual_asset_id: str) -> VisualAsset | None:
    return VisualAsset.query.filter_by(project_id=project_id, id=visual_asset_id).first()


def serialize_visual_asset(asset: VisualAsset) -> Dict[str, Any]:
    return {
        "id": str(asset.id),
        "project_id": str(asset.project_id) if asset.project_id else None,
        "generated_output_id": str(asset.generated_output_id) if asset.generated_output_id else None,
        "asset_name": asset.asset_name,
        "asset_type": asset.asset_type,
        "prompt": asset.prompt,
        "negative_prompt": asset.negative_prompt,
        "provider": asset.provider,
        "status": asset.status,
        "file_path": asset.file_path,
        "uri": asset.uri,
        "metadata": asset.metadata_json,
        "created_at": asset.created_at.isoformat() if asset.created_at else None,
        "updated_at": asset.updated_at.isoformat() if asset.updated_at else None,
    }
