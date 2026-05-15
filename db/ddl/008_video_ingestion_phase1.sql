-- Run this script while connected to personal_branding_os.

ALTER TABLE media.video_asset
    ADD COLUMN IF NOT EXISTS project_id UUID REFERENCES content.content_project(id) ON DELETE CASCADE;

ALTER TABLE media.video_asset
    ADD COLUMN IF NOT EXISTS file_path TEXT;

ALTER TABLE media.video_asset
    ADD COLUMN IF NOT EXISTS final_file_path TEXT;

ALTER TABLE media.video_asset
    ADD COLUMN IF NOT EXISTS status VARCHAR(50) NOT NULL DEFAULT 'uploaded';

ALTER TABLE media.video_asset
    DROP CONSTRAINT IF EXISTS ck_video_asset_status;

ALTER TABLE media.video_asset
    ADD CONSTRAINT ck_video_asset_status
    CHECK (status IN ('planned', 'uploaded', 'processing', 'processed', 'recorded', 'edited', 'approved', 'published', 'archived', 'failed'));

CREATE INDEX IF NOT EXISTS ix_video_asset_project_id ON media.video_asset(project_id);
CREATE INDEX IF NOT EXISTS ix_video_asset_status ON media.video_asset(status);
CREATE INDEX IF NOT EXISTS ix_video_asset_final_file_path ON media.video_asset(final_file_path);
