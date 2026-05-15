from datetime import datetime, timezone

from sqlalchemy.dialects.postgresql import JSONB

from extensions import db


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class JsonDict(db.TypeDecorator):
    """Use JSONB in PostgreSQL and generic JSON in local test databases."""

    impl = db.JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB)
        return dialect.type_descriptor(db.JSON)


class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )


class ContentProject(TimestampMixin, db.Model):
    __tablename__ = "content_project"
    __table_args__ = {"schema": "content"}

    id = db.Column(db.String(36), primary_key=True)
    brand_profile_id = db.Column(
        db.String(36),
        db.ForeignKey("branding.brand_profile.id"),
        nullable=True,
        index=True,
    )
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    content_type = db.Column(db.String(80), nullable=False)
    audience = db.Column(db.Text, nullable=True)
    tone = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), nullable=False, default="draft")
    owner = db.Column(db.String(255), nullable=True)
    metadata_json = db.Column(JsonDict, nullable=False, default=dict)


class GeneratedOutput(TimestampMixin, db.Model):
    __tablename__ = "generated_output"
    __table_args__ = {"schema": "content"}

    id = db.Column(db.String(36), primary_key=True)
    topic_id = db.Column(db.String(36), nullable=False, index=True)
    project_id = db.Column(
        db.String(36),
        db.ForeignKey("content.content_project.id"),
        nullable=False,
        index=True,
    )
    section_name = db.Column(db.String(120), nullable=False, index=True)
    agent_name = db.Column(db.String(120), nullable=True)
    prompt_version = db.Column(db.String(80), nullable=True)
    model_name = db.Column(db.String(120), nullable=True)
    workflow_version = db.Column(db.String(80), nullable=True)
    topic = db.Column(db.Text, nullable=False)
    duration = db.Column(db.String(80), nullable=True)
    content_type = db.Column(db.String(80), nullable=False)
    output_mode = db.Column(db.String(80), nullable=True)
    payload = db.Column(JsonDict, nullable=False, default=dict)
    research = db.Column(JsonDict, nullable=False, default=dict)
    insights = db.Column(JsonDict, nullable=False, default=dict)
    script_payload = db.Column(JsonDict, nullable=False, default=dict)
    visual_payload = db.Column(JsonDict, nullable=False, default=dict)
    distribution_payload = db.Column(JsonDict, nullable=False, default=dict)
    json_export_path = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), nullable=False, default="generated")
    is_latest = db.Column(db.Boolean, nullable=False, default=True)
    metadata_json = db.Column(JsonDict, nullable=False, default=dict)


class ReviewFeedback(TimestampMixin, db.Model):
    __tablename__ = "review_feedback"
    __table_args__ = {"schema": "content"}

    id = db.Column(db.String(36), primary_key=True)
    project_id = db.Column(
        db.String(36),
        db.ForeignKey("content.content_project.id"),
        nullable=True,
        index=True,
    )
    generated_output_id = db.Column(
        db.String(36),
        db.ForeignKey("content.generated_output.id"),
        nullable=True,
        index=True,
    )
    reviewer = db.Column(db.String(255), nullable=True)
    feedback_type = db.Column(db.String(80), nullable=False, default="general")
    rating = db.Column(db.Integer, nullable=True)
    comments = db.Column(db.Text, nullable=True)
    feedback_payload = db.Column(JsonDict, nullable=False, default=dict)
    status = db.Column(db.String(50), nullable=False, default="open")


class ApprovalGate(TimestampMixin, db.Model):
    __tablename__ = "approval_gate"
    __table_args__ = {"schema": "workflow"}

    id = db.Column(db.String(36), primary_key=True)
    project_id = db.Column(
        db.String(36),
        db.ForeignKey("content.content_project.id"),
        nullable=True,
        index=True,
    )
    generated_output_id = db.Column(
        db.String(36),
        db.ForeignKey("content.generated_output.id"),
        nullable=True,
        index=True,
    )
    gate_name = db.Column(db.String(120), nullable=False)
    gate_order = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(50), nullable=False, default="pending")
    approver = db.Column(db.String(255), nullable=True)
    decision_notes = db.Column(db.Text, nullable=True)
    decided_at = db.Column(db.DateTime(timezone=True), nullable=True)


class WorkflowEvent(TimestampMixin, db.Model):
    __tablename__ = "workflow_event"
    __table_args__ = {"schema": "workflow"}

    id = db.Column(db.String(36), primary_key=True)
    generated_output_id = db.Column(
        db.String(36),
        db.ForeignKey("content.generated_output.id"),
        nullable=True,
        index=True,
    )
    project_id = db.Column(
        db.String(36),
        db.ForeignKey("content.content_project.id"),
        nullable=True,
        index=True,
    )
    event_type = db.Column(db.String(120), nullable=False)
    agent_name = db.Column(db.String(120), nullable=True)
    status = db.Column(db.String(50), nullable=False, default="completed")
    payload = db.Column(JsonDict, nullable=False, default=dict)
    occurred_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)


class BrandProfile(TimestampMixin, db.Model):
    __tablename__ = "brand_profile"
    __table_args__ = {"schema": "branding"}

    id = db.Column(db.String(36), primary_key=True)
    creator_name = db.Column(db.String(255), nullable=False)
    positioning = db.Column(db.String(255), nullable=True)
    tone = db.Column(db.Text, nullable=True)
    profile_payload = db.Column(JsonDict, nullable=False, default=dict)
    status = db.Column(db.String(50), nullable=False, default="active")
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class BrandAsset(TimestampMixin, db.Model):
    __tablename__ = "brand_asset"
    __table_args__ = {"schema": "branding"}

    id = db.Column(db.String(36), primary_key=True)
    brand_profile_id = db.Column(
        db.String(36),
        db.ForeignKey("branding.brand_profile.id"),
        nullable=True,
        index=True,
    )
    asset_type = db.Column(db.String(80), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    uri = db.Column(db.Text, nullable=True)
    asset_payload = db.Column(JsonDict, nullable=False, default=dict)
    status = db.Column(db.String(50), nullable=False, default="active")


class VisualAsset(TimestampMixin, db.Model):
    __tablename__ = "visual_asset"
    __table_args__ = {"schema": "media"}

    id = db.Column(db.String(36), primary_key=True)
    project_id = db.Column(
        db.String(36),
        db.ForeignKey("content.content_project.id"),
        nullable=True,
        index=True,
    )
    generated_output_id = db.Column(
        db.String(36),
        db.ForeignKey("content.generated_output.id"),
        nullable=True,
        index=True,
    )
    asset_name = db.Column(db.String(255), nullable=False)
    asset_type = db.Column(db.String(80), nullable=False)
    prompt = db.Column(db.Text, nullable=True)
    negative_prompt = db.Column(db.Text, nullable=True)
    uri = db.Column(db.Text, nullable=True)
    file_path = db.Column(db.Text, nullable=True)
    provider = db.Column(db.String(80), nullable=False, default="manual")
    status = db.Column(db.String(50), nullable=False, default="draft")
    metadata_json = db.Column(JsonDict, nullable=False, default=dict)


class VideoAsset(TimestampMixin, db.Model):
    __tablename__ = "video_asset"
    __table_args__ = {"schema": "media"}

    id = db.Column(db.String(36), primary_key=True)
    project_id = db.Column(
        db.String(36),
        db.ForeignKey("content.content_project.id"),
        nullable=True,
        index=True,
    )
    generated_output_id = db.Column(
        db.String(36),
        db.ForeignKey("content.generated_output.id"),
        nullable=True,
        index=True,
    )
    title = db.Column(db.String(255), nullable=False)
    uri = db.Column(db.Text, nullable=True)
    file_path = db.Column(db.Text, nullable=True)
    final_file_path = db.Column(db.Text, nullable=True)
    duration_seconds = db.Column(db.Integer, nullable=True)
    format = db.Column(db.String(80), nullable=True)
    status = db.Column(db.String(50), nullable=False, default="uploaded")
    metadata_json = db.Column(JsonDict, nullable=False, default=dict)


class DocumentAsset(TimestampMixin, db.Model):
    __tablename__ = "document_asset"
    __table_args__ = {"schema": "media"}

    id = db.Column(db.String(36), primary_key=True)
    project_id = db.Column(
        db.String(36),
        db.ForeignKey("content.content_project.id"),
        nullable=True,
        index=True,
    )
    generated_output_id = db.Column(
        db.String(36),
        db.ForeignKey("content.generated_output.id"),
        nullable=True,
        index=True,
    )
    title = db.Column(db.String(255), nullable=False)
    document_type = db.Column(db.String(80), nullable=False)
    uri = db.Column(db.Text, nullable=True)
    file_path = db.Column(db.Text, nullable=True)
    format = db.Column(db.String(80), nullable=True)
    status = db.Column(db.String(50), nullable=False, default="generated")
    metadata_json = db.Column(JsonDict, nullable=False, default=dict)


class PlatformMetric(TimestampMixin, db.Model):
    __tablename__ = "platform_metric"
    __table_args__ = {"schema": "analytics"}

    id = db.Column(db.String(36), primary_key=True)
    generated_output_id = db.Column(
        db.String(36),
        db.ForeignKey("content.generated_output.id"),
        nullable=True,
        index=True,
    )
    platform = db.Column(db.String(80), nullable=False)
    metric_name = db.Column(db.String(120), nullable=False)
    metric_value = db.Column(db.Numeric(18, 4), nullable=False)
    measured_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    metadata_json = db.Column(JsonDict, nullable=False, default=dict)
