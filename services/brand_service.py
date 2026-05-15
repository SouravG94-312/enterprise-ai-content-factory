import json
import uuid
from pathlib import Path
from typing import Any, Dict, List

from flask import has_app_context
from sqlalchemy import desc
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from extensions import db
from models import BrandAsset, BrandProfile

BRAND_MEMORY_PATH = Path("brand") / "brand_memory.json"
LEGACY_BRAND_MEMORY_PATH = Path("config") / "brand_memory.json"
BRAND_ASSET_ROOT = Path("brand") / "assets"
ALLOWED_ASSET_TYPES = {"logo", "watermark", "intro_template", "outro_template", "document_template"}


def load_brand_memory() -> Dict[str, Any]:
    """Load creator brand memory from DB, falling back to JSON seed files."""
    profile = active_brand_profile()
    if profile:
        return profile.profile_payload or fallback_brand_memory()
    return fallback_brand_memory()


def active_brand_profile() -> BrandProfile | None:
    if not has_app_context():
        return None
    try:
        return (
            BrandProfile.query.filter_by(is_active=True)
            .order_by(desc(BrandProfile.updated_at))
            .first()
        )
    except Exception:
        db.session.rollback()
        return None


def fallback_brand_memory() -> Dict[str, Any]:
    for path in [BRAND_MEMORY_PATH, LEGACY_BRAND_MEMORY_PATH]:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    return {
        "creator_name": "Sourav Ghosh",
        "brand_positioning": "Enterprise AI Insider",
        "preferred_tone": "Executive, calm authority, practical",
        "signature_concepts": [],
    }


def get_brand_profile() -> Dict[str, Any]:
    profile = active_brand_profile()
    if profile:
        return {"source": "database", "profile": serialize_brand_profile(profile)}
    return {"source": "json_seed", "profile": payload_to_profile(fallback_brand_memory())}


def upsert_brand_profile(data: Dict[str, Any]) -> Dict[str, Any]:
    payload = data.get("profile_payload") or data
    profile = active_brand_profile()
    if not profile:
        profile = BrandProfile(
            id=str(uuid.uuid4()),
            creator_name=payload.get("creator_name") or "Sourav Ghosh",
            positioning=payload.get("brand_positioning") or payload.get("positioning"),
            tone=payload.get("preferred_tone") or payload.get("tone"),
            profile_payload=payload,
            status="active",
            is_active=True,
        )
        db.session.add(profile)
    else:
        profile.creator_name = payload.get("creator_name") or profile.creator_name
        profile.positioning = payload.get("brand_positioning") or payload.get("positioning") or profile.positioning
        profile.tone = payload.get("preferred_tone") or payload.get("tone") or profile.tone
        profile.profile_payload = {**(profile.profile_payload or {}), **payload}
        profile.status = "active"
        profile.is_active = True
    db.session.commit()
    return serialize_brand_profile(profile)


def upload_brand_asset(file: FileStorage, asset_type: str, name: str | None = None) -> Dict[str, Any]:
    if asset_type not in ALLOWED_ASSET_TYPES:
        raise ValueError(f"asset_type must be one of: {', '.join(sorted(ALLOWED_ASSET_TYPES))}")
    if not file or not file.filename:
        raise ValueError("asset file is required")

    filename = secure_filename(file.filename)
    asset_id = str(uuid.uuid4())
    folder = BRAND_ASSET_ROOT / asset_type
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{asset_id}_{filename}"
    file.save(path)

    profile = active_brand_profile()
    asset = BrandAsset(
        id=asset_id,
        brand_profile_id=profile.id if profile else None,
        asset_type=asset_type,
        name=name or Path(filename).stem,
        uri=str(path.resolve()),
        asset_payload={"original_filename": file.filename},
        status="active",
    )
    db.session.add(asset)
    db.session.commit()
    return serialize_brand_asset(asset)


def list_brand_assets(asset_type: str | None = None) -> List[Dict[str, Any]]:
    query = BrandAsset.query
    if asset_type:
        query = query.filter_by(asset_type=asset_type)
    assets = query.order_by(desc(BrandAsset.created_at)).all()
    return [serialize_brand_asset(asset) for asset in assets]


def payload_to_profile(payload: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": None,
        "creator_name": payload.get("creator_name"),
        "positioning": payload.get("brand_positioning") or payload.get("positioning"),
        "tone": payload.get("preferred_tone") or payload.get("tone"),
        "profile_payload": payload,
        "status": "seed",
        "is_active": True,
    }


def serialize_brand_profile(profile: BrandProfile) -> Dict[str, Any]:
    return {
        "id": str(profile.id),
        "creator_name": profile.creator_name,
        "positioning": profile.positioning,
        "tone": profile.tone,
        "profile_payload": profile.profile_payload,
        "status": profile.status,
        "is_active": profile.is_active,
        "created_at": profile.created_at.isoformat() if profile.created_at else None,
        "updated_at": profile.updated_at.isoformat() if profile.updated_at else None,
    }


def serialize_brand_asset(asset: BrandAsset) -> Dict[str, Any]:
    return {
        "id": str(asset.id),
        "brand_profile_id": str(asset.brand_profile_id) if asset.brand_profile_id else None,
        "asset_type": asset.asset_type,
        "name": asset.name,
        "uri": asset.uri,
        "metadata": asset.asset_payload,
        "status": asset.status,
        "created_at": asset.created_at.isoformat() if asset.created_at else None,
        "updated_at": asset.updated_at.isoformat() if asset.updated_at else None,
    }
