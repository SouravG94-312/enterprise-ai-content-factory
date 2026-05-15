CREATE SCHEMA IF NOT EXISTS branding;
CREATE SCHEMA IF NOT EXISTS content;
CREATE SCHEMA IF NOT EXISTS media;
CREATE SCHEMA IF NOT EXISTS workflow;
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE IF NOT EXISTS content.content_project (
    id VARCHAR(36) PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    content_type VARCHAR(80),
    status VARCHAR(50) NOT NULL DEFAULT 'draft',
    owner VARCHAR(255),
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS content.generated_output (
    id VARCHAR(36) PRIMARY KEY,
    topic_id VARCHAR(36) NOT NULL UNIQUE,
    project_id VARCHAR(36) REFERENCES content.content_project(id),
    topic TEXT NOT NULL,
    duration VARCHAR(80),
    content_type VARCHAR(80),
    output_mode VARCHAR(80),
    payload JSONB NOT NULL,
    json_export_path TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_generated_output_topic_id ON content.generated_output(topic_id);
CREATE INDEX IF NOT EXISTS ix_generated_output_project_id ON content.generated_output(project_id);

CREATE TABLE IF NOT EXISTS content.review_feedback (
    id VARCHAR(36) PRIMARY KEY,
    generated_output_id VARCHAR(36) NOT NULL REFERENCES content.generated_output(id),
    reviewer VARCHAR(255),
    feedback_type VARCHAR(80) NOT NULL DEFAULT 'general',
    rating INTEGER,
    comments TEXT,
    feedback_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_review_feedback_generated_output_id ON content.review_feedback(generated_output_id);

CREATE TABLE IF NOT EXISTS workflow.approval_gate (
    id VARCHAR(36) PRIMARY KEY,
    generated_output_id VARCHAR(36) NOT NULL REFERENCES content.generated_output(id),
    gate_name VARCHAR(120) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    approver VARCHAR(255),
    decision_notes TEXT,
    decided_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_approval_gate_generated_output_id ON workflow.approval_gate(generated_output_id);

CREATE TABLE IF NOT EXISTS workflow.workflow_event (
    id VARCHAR(36) PRIMARY KEY,
    generated_output_id VARCHAR(36) REFERENCES content.generated_output(id),
    project_id VARCHAR(36) REFERENCES content.content_project(id),
    event_type VARCHAR(120) NOT NULL,
    agent_name VARCHAR(120),
    status VARCHAR(50) NOT NULL DEFAULT 'completed',
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_workflow_event_generated_output_id ON workflow.workflow_event(generated_output_id);
CREATE INDEX IF NOT EXISTS ix_workflow_event_project_id ON workflow.workflow_event(project_id);

CREATE TABLE IF NOT EXISTS branding.brand_profile (
    id VARCHAR(36) PRIMARY KEY,
    creator_name VARCHAR(255) NOT NULL,
    positioning VARCHAR(255),
    tone TEXT,
    profile_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS branding.brand_asset (
    id VARCHAR(36) PRIMARY KEY,
    brand_profile_id VARCHAR(36) REFERENCES branding.brand_profile(id),
    asset_type VARCHAR(80) NOT NULL,
    name VARCHAR(255) NOT NULL,
    uri TEXT,
    asset_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_brand_asset_brand_profile_id ON branding.brand_asset(brand_profile_id);

CREATE TABLE IF NOT EXISTS media.visual_asset (
    id VARCHAR(36) PRIMARY KEY,
    generated_output_id VARCHAR(36) REFERENCES content.generated_output(id),
    asset_name VARCHAR(255) NOT NULL,
    asset_type VARCHAR(80) NOT NULL,
    prompt TEXT,
    negative_prompt TEXT,
    uri TEXT,
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_visual_asset_generated_output_id ON media.visual_asset(generated_output_id);

CREATE TABLE IF NOT EXISTS media.video_asset (
    id VARCHAR(36) PRIMARY KEY,
    generated_output_id VARCHAR(36) REFERENCES content.generated_output(id),
    title VARCHAR(255) NOT NULL,
    uri TEXT,
    duration_seconds INTEGER,
    format VARCHAR(80),
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_video_asset_generated_output_id ON media.video_asset(generated_output_id);

CREATE TABLE IF NOT EXISTS media.document_asset (
    id VARCHAR(36) PRIMARY KEY,
    generated_output_id VARCHAR(36) REFERENCES content.generated_output(id),
    title VARCHAR(255) NOT NULL,
    document_type VARCHAR(80) NOT NULL,
    uri TEXT,
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_document_asset_generated_output_id ON media.document_asset(generated_output_id);

CREATE TABLE IF NOT EXISTS analytics.platform_metric (
    id VARCHAR(36) PRIMARY KEY,
    generated_output_id VARCHAR(36) REFERENCES content.generated_output(id),
    platform VARCHAR(80) NOT NULL,
    metric_name VARCHAR(120) NOT NULL,
    metric_value NUMERIC(18, 4) NOT NULL,
    measured_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_platform_metric_generated_output_id ON analytics.platform_metric(generated_output_id);
CREATE INDEX IF NOT EXISTS ix_platform_metric_platform_name ON analytics.platform_metric(platform, metric_name);
