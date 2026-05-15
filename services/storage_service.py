import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

DATA_DIR = os.path.join(os.getcwd(), "data")
os.makedirs(DATA_DIR, exist_ok=True)


def save_content(topic_id: str, data: Dict[str, Any]) -> str:
    file_path = os.path.join(DATA_DIR, f"{topic_id}.json")
    payload = dict(data)
    payload.setdefault("metadata", {})
    payload["metadata"]["saved_at_utc"] = datetime.now(timezone.utc).isoformat()
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    return file_path


def get_content(topic_id: str) -> Dict[str, Any]:
    file_path = os.path.join(DATA_DIR, f"{topic_id}.json")
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"No content found for topic_id={topic_id}")
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def list_content() -> List[Dict[str, Any]]:
    items = []
    for filename in os.listdir(DATA_DIR):
        if filename.endswith(".json"):
            path = os.path.join(DATA_DIR, filename)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    doc = json.load(f)
            except (json.JSONDecodeError, OSError):
                continue
            items.append({
                "topic_id": doc.get("topic_id", filename.replace(".json", "")),
                "topic": doc.get("topic"),
                "duration": doc.get("duration"),
                "content_type": doc.get("content_type"),
                "saved_at_utc": doc.get("metadata", {}).get("saved_at_utc"),
            })
    return sorted(items, key=lambda x: x.get("saved_at_utc") or "", reverse=True)
