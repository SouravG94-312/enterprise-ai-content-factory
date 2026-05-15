import uuid


def generate_topic_id() -> str:
    return str(uuid.uuid4())
