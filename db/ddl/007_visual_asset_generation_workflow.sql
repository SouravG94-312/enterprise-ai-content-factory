-- Run this script while connected to personal_branding_os.
-- Adds provider/status/file tracking for visual asset review and generation.

ALTER TABLE media.visual_asset
    ADD COLUMN IF NOT EXISTS project_id UUID REFERENCES content.content_project(id) ON DELETE CASCADE,
    ADD COLUMN IF NOT EXISTS file_path TEXT,
    ADD COLUMN IF NOT EXISTS provider VARCHAR(80) NOT NULL DEFAULT 'manual',
    ADD COLUMN IF NOT EXISTS status VARCHAR(50) NOT NULL DEFAULT 'draft';

ALTER TABLE media.visual_asset
    DROP CONSTRAINT IF EXISTS ck_visual_asset_status;

ALTER TABLE media.visual_asset
    ADD CONSTRAINT ck_visual_asset_status
    CHECK (status IN ('draft', 'approved_for_generation', 'generated', 'rejected'));

CREATE INDEX IF NOT EXISTS ix_visual_asset_project_id ON media.visual_asset(project_id);
CREATE INDEX IF NOT EXISTS ix_visual_asset_status ON media.visual_asset(status);
CREATE INDEX IF NOT EXISTS ix_visual_asset_provider ON media.visual_asset(provider);
