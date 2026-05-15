-- Run this script while connected to personal_branding_os.

CREATE TABLE IF NOT EXISTS branding.brand_profile (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    creator_name VARCHAR(255) NOT NULL,
    positioning VARCHAR(255),
    tone TEXT,
    profile_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_brand_profile_status
        CHECK (status IN ('active', 'inactive', 'archived'))
);

CREATE TABLE IF NOT EXISTS branding.brand_asset (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    brand_profile_id UUID REFERENCES branding.brand_profile(id) ON DELETE SET NULL,
    asset_type VARCHAR(80) NOT NULL,
    name VARCHAR(255) NOT NULL,
    uri TEXT,
    asset_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_brand_asset_status
        CHECK (status IN ('active', 'inactive', 'archived'))
);

CREATE TABLE IF NOT EXISTS content.content_project (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    brand_profile_id UUID REFERENCES branding.brand_profile(id) ON DELETE SET NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    content_type VARCHAR(80) NOT NULL,
    audience TEXT,
    tone TEXT,
    owner VARCHAR(255),
    status VARCHAR(50) NOT NULL DEFAULT 'draft',
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_content_project_status
        CHECK (status IN (
            'draft', 'generating', 'review', 'approved', 'published', 'archived', 'failed',
            'topic_created', 'content_generated', 'script_review', 'script_approved',
            'image_prompts_generated', 'image_prompts_approved', 'images_generated_or_uploaded',
            'raw_video_uploaded', 'video_processing', 'final_video_ready', 'final_video_approved',
            'documents_generated', 'publishing_package_ready', 'analytics_available'
        ))
);

CREATE TABLE IF NOT EXISTS content.generated_output (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES content.content_project(id) ON DELETE CASCADE,
    topic_id UUID NOT NULL DEFAULT gen_random_uuid(),
    section_name VARCHAR(120) NOT NULL,
    agent_name VARCHAR(120),
    prompt_version VARCHAR(80),
    topic TEXT NOT NULL,
    duration VARCHAR(80),
    content_type VARCHAR(80) NOT NULL,
    output_mode VARCHAR(80),
    model_name VARCHAR(120),
    workflow_version VARCHAR(80),
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    research JSONB NOT NULL DEFAULT '{}'::jsonb,
    insights JSONB NOT NULL DEFAULT '{}'::jsonb,
    script_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    visual_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    distribution_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    json_export_path TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'generated',
    is_latest BOOLEAN NOT NULL DEFAULT TRUE,
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_generated_output_status
        CHECK (status IN ('generated', 'review', 'approved', 'rejected', 'published', 'archived', 'failed'))
);

CREATE TABLE IF NOT EXISTS content.review_feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES content.content_project(id) ON DELETE CASCADE,
    generated_output_id UUID REFERENCES content.generated_output(id) ON DELETE CASCADE,
    reviewer VARCHAR(255),
    feedback_type VARCHAR(80) NOT NULL DEFAULT 'general',
    rating INTEGER,
    comments TEXT,
    feedback_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'open',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_review_feedback_rating
        CHECK (rating IS NULL OR rating BETWEEN 1 AND 10),
    CONSTRAINT ck_review_feedback_status
        CHECK (status IN ('open', 'resolved', 'dismissed', 'archived'))
);

CREATE TABLE IF NOT EXISTS workflow.approval_gate (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES content.content_project(id) ON DELETE CASCADE,
    generated_output_id UUID REFERENCES content.generated_output(id) ON DELETE CASCADE,
    gate_name VARCHAR(120) NOT NULL,
    gate_order INTEGER NOT NULL DEFAULT 1,
    approver VARCHAR(255),
    decision_notes TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    decided_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_approval_gate_status
        CHECK (status IN ('pending', 'approved', 'rejected', 'skipped', 'archived'))
);

CREATE TABLE IF NOT EXISTS workflow.workflow_event (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES content.content_project(id) ON DELETE CASCADE,
    generated_output_id UUID REFERENCES content.generated_output(id) ON DELETE CASCADE,
    event_type VARCHAR(120) NOT NULL,
    agent_name VARCHAR(120),
    status VARCHAR(50) NOT NULL DEFAULT 'completed',
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_workflow_event_status
        CHECK (status IN ('queued', 'running', 'completed', 'failed', 'skipped'))
);

CREATE TABLE IF NOT EXISTS media.visual_asset (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES content.content_project(id) ON DELETE CASCADE,
    generated_output_id UUID REFERENCES content.generated_output(id) ON DELETE CASCADE,
    asset_name VARCHAR(255) NOT NULL,
    asset_type VARCHAR(80) NOT NULL,
    prompt TEXT,
    negative_prompt TEXT,
    uri TEXT,
    file_path TEXT,
    provider VARCHAR(80) NOT NULL DEFAULT 'manual',
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'draft',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_visual_asset_status
        CHECK (status IN ('draft', 'approved_for_generation', 'generated', 'rejected'))
);

CREATE TABLE IF NOT EXISTS media.video_asset (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES content.content_project(id) ON DELETE CASCADE,
    generated_output_id UUID REFERENCES content.generated_output(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    uri TEXT,
    file_path TEXT,
    final_file_path TEXT,
    duration_seconds INTEGER,
    format VARCHAR(80),
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'uploaded',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_video_asset_duration
        CHECK (duration_seconds IS NULL OR duration_seconds >= 0),
    CONSTRAINT ck_video_asset_status
        CHECK (status IN ('planned', 'uploaded', 'processing', 'processed', 'recorded', 'edited', 'approved', 'published', 'archived', 'failed'))
);

CREATE TABLE IF NOT EXISTS media.document_asset (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES content.content_project(id) ON DELETE CASCADE,
    generated_output_id UUID REFERENCES content.generated_output(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    document_type VARCHAR(80) NOT NULL,
    uri TEXT,
    file_path TEXT,
    format VARCHAR(80),
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'generated',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_document_asset_status
        CHECK (status IN ('planned', 'generated', 'approved', 'published', 'archived', 'failed'))
);

CREATE TABLE IF NOT EXISTS analytics.platform_metric (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES content.content_project(id) ON DELETE CASCADE,
    generated_output_id UUID REFERENCES content.generated_output(id) ON DELETE CASCADE,
    platform VARCHAR(80) NOT NULL,
    metric_name VARCHAR(120) NOT NULL,
    metric_value NUMERIC(18, 4) NOT NULL,
    metric_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    measured_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_platform_metric_status
        CHECK (status IN ('active', 'corrected', 'ignored', 'archived'))
);

CREATE INDEX IF NOT EXISTS ix_brand_profile_status ON branding.brand_profile(status);
CREATE INDEX IF NOT EXISTS ix_brand_profile_created_at ON branding.brand_profile(created_at);
CREATE INDEX IF NOT EXISTS ix_brand_asset_brand_profile_id ON branding.brand_asset(brand_profile_id);
CREATE INDEX IF NOT EXISTS ix_brand_asset_status ON branding.brand_asset(status);
CREATE INDEX IF NOT EXISTS ix_brand_asset_created_at ON branding.brand_asset(created_at);

CREATE INDEX IF NOT EXISTS ix_content_project_brand_profile_id ON content.content_project(brand_profile_id);
CREATE INDEX IF NOT EXISTS ix_content_project_content_type ON content.content_project(content_type);
CREATE INDEX IF NOT EXISTS ix_content_project_status ON content.content_project(status);
CREATE INDEX IF NOT EXISTS ix_content_project_created_at ON content.content_project(created_at);

CREATE INDEX IF NOT EXISTS ix_generated_output_project_id ON content.generated_output(project_id);
CREATE INDEX IF NOT EXISTS ix_generated_output_topic_id ON content.generated_output(topic_id);
CREATE INDEX IF NOT EXISTS ix_generated_output_section_name ON content.generated_output(section_name);
CREATE INDEX IF NOT EXISTS ix_generated_output_agent_name ON content.generated_output(agent_name);
CREATE INDEX IF NOT EXISTS ix_generated_output_is_latest ON content.generated_output(is_latest);
CREATE INDEX IF NOT EXISTS ix_generated_output_status ON content.generated_output(status);
CREATE INDEX IF NOT EXISTS ix_generated_output_created_at ON content.generated_output(created_at);
CREATE INDEX IF NOT EXISTS ix_generated_output_content_type ON content.generated_output(content_type);
CREATE INDEX IF NOT EXISTS ix_generated_output_payload_gin ON content.generated_output USING GIN (payload);
CREATE INDEX IF NOT EXISTS ix_generated_output_project_section_created
    ON content.generated_output(project_id, section_name, created_at DESC);

CREATE INDEX IF NOT EXISTS ix_review_feedback_project_id ON content.review_feedback(project_id);
CREATE INDEX IF NOT EXISTS ix_review_feedback_generated_output_id ON content.review_feedback(generated_output_id);
CREATE INDEX IF NOT EXISTS ix_review_feedback_status ON content.review_feedback(status);
CREATE INDEX IF NOT EXISTS ix_review_feedback_created_at ON content.review_feedback(created_at);

CREATE INDEX IF NOT EXISTS ix_approval_gate_project_id ON workflow.approval_gate(project_id);
CREATE INDEX IF NOT EXISTS ix_approval_gate_generated_output_id ON workflow.approval_gate(generated_output_id);
CREATE INDEX IF NOT EXISTS ix_approval_gate_status ON workflow.approval_gate(status);
CREATE INDEX IF NOT EXISTS ix_approval_gate_created_at ON workflow.approval_gate(created_at);

CREATE INDEX IF NOT EXISTS ix_workflow_event_project_id ON workflow.workflow_event(project_id);
CREATE INDEX IF NOT EXISTS ix_workflow_event_generated_output_id ON workflow.workflow_event(generated_output_id);
CREATE INDEX IF NOT EXISTS ix_workflow_event_status ON workflow.workflow_event(status);
CREATE INDEX IF NOT EXISTS ix_workflow_event_created_at ON workflow.workflow_event(created_at);

CREATE INDEX IF NOT EXISTS ix_visual_asset_project_id ON media.visual_asset(project_id);
CREATE INDEX IF NOT EXISTS ix_visual_asset_generated_output_id ON media.visual_asset(generated_output_id);
CREATE INDEX IF NOT EXISTS ix_visual_asset_status ON media.visual_asset(status);
CREATE INDEX IF NOT EXISTS ix_visual_asset_provider ON media.visual_asset(provider);
CREATE INDEX IF NOT EXISTS ix_visual_asset_created_at ON media.visual_asset(created_at);

CREATE INDEX IF NOT EXISTS ix_video_asset_project_id ON media.video_asset(project_id);
CREATE INDEX IF NOT EXISTS ix_video_asset_generated_output_id ON media.video_asset(generated_output_id);
CREATE INDEX IF NOT EXISTS ix_video_asset_status ON media.video_asset(status);
CREATE INDEX IF NOT EXISTS ix_video_asset_final_file_path ON media.video_asset(final_file_path);
CREATE INDEX IF NOT EXISTS ix_video_asset_created_at ON media.video_asset(created_at);

CREATE INDEX IF NOT EXISTS ix_document_asset_project_id ON media.document_asset(project_id);
CREATE INDEX IF NOT EXISTS ix_document_asset_generated_output_id ON media.document_asset(generated_output_id);
CREATE INDEX IF NOT EXISTS ix_document_asset_status ON media.document_asset(status);
CREATE INDEX IF NOT EXISTS ix_document_asset_file_path ON media.document_asset(file_path);
CREATE INDEX IF NOT EXISTS ix_document_asset_created_at ON media.document_asset(created_at);

CREATE INDEX IF NOT EXISTS ix_platform_metric_project_id ON analytics.platform_metric(project_id);
CREATE INDEX IF NOT EXISTS ix_platform_metric_generated_output_id ON analytics.platform_metric(generated_output_id);
CREATE INDEX IF NOT EXISTS ix_platform_metric_platform ON analytics.platform_metric(platform);
CREATE INDEX IF NOT EXISTS ix_platform_metric_status ON analytics.platform_metric(status);
CREATE INDEX IF NOT EXISTS ix_platform_metric_created_at ON analytics.platform_metric(created_at);
CREATE INDEX IF NOT EXISTS ix_platform_metric_platform_metric_name ON analytics.platform_metric(platform, metric_name);

DROP TRIGGER IF EXISTS trg_brand_profile_updated_at ON branding.brand_profile;
CREATE TRIGGER trg_brand_profile_updated_at
BEFORE UPDATE ON branding.brand_profile
FOR EACH ROW EXECUTE FUNCTION workflow.set_updated_at();

DROP TRIGGER IF EXISTS trg_brand_asset_updated_at ON branding.brand_asset;
CREATE TRIGGER trg_brand_asset_updated_at
BEFORE UPDATE ON branding.brand_asset
FOR EACH ROW EXECUTE FUNCTION workflow.set_updated_at();

DROP TRIGGER IF EXISTS trg_content_project_updated_at ON content.content_project;
CREATE TRIGGER trg_content_project_updated_at
BEFORE UPDATE ON content.content_project
FOR EACH ROW EXECUTE FUNCTION workflow.set_updated_at();

DROP TRIGGER IF EXISTS trg_generated_output_updated_at ON content.generated_output;
CREATE TRIGGER trg_generated_output_updated_at
BEFORE UPDATE ON content.generated_output
FOR EACH ROW EXECUTE FUNCTION workflow.set_updated_at();

DROP TRIGGER IF EXISTS trg_review_feedback_updated_at ON content.review_feedback;
CREATE TRIGGER trg_review_feedback_updated_at
BEFORE UPDATE ON content.review_feedback
FOR EACH ROW EXECUTE FUNCTION workflow.set_updated_at();

DROP TRIGGER IF EXISTS trg_approval_gate_updated_at ON workflow.approval_gate;
CREATE TRIGGER trg_approval_gate_updated_at
BEFORE UPDATE ON workflow.approval_gate
FOR EACH ROW EXECUTE FUNCTION workflow.set_updated_at();

DROP TRIGGER IF EXISTS trg_workflow_event_updated_at ON workflow.workflow_event;
CREATE TRIGGER trg_workflow_event_updated_at
BEFORE UPDATE ON workflow.workflow_event
FOR EACH ROW EXECUTE FUNCTION workflow.set_updated_at();

DROP TRIGGER IF EXISTS trg_visual_asset_updated_at ON media.visual_asset;
CREATE TRIGGER trg_visual_asset_updated_at
BEFORE UPDATE ON media.visual_asset
FOR EACH ROW EXECUTE FUNCTION workflow.set_updated_at();

DROP TRIGGER IF EXISTS trg_video_asset_updated_at ON media.video_asset;
CREATE TRIGGER trg_video_asset_updated_at
BEFORE UPDATE ON media.video_asset
FOR EACH ROW EXECUTE FUNCTION workflow.set_updated_at();

DROP TRIGGER IF EXISTS trg_document_asset_updated_at ON media.document_asset;
CREATE TRIGGER trg_document_asset_updated_at
BEFORE UPDATE ON media.document_asset
FOR EACH ROW EXECUTE FUNCTION workflow.set_updated_at();

DROP TRIGGER IF EXISTS trg_platform_metric_updated_at ON analytics.platform_metric;
CREATE TRIGGER trg_platform_metric_updated_at
BEFORE UPDATE ON analytics.platform_metric
FOR EACH ROW EXECUTE FUNCTION workflow.set_updated_at();
