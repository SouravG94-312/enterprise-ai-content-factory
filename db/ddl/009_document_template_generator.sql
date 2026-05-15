-- Run this script while connected to personal_branding_os.

ALTER TABLE media.document_asset
    ADD COLUMN IF NOT EXISTS project_id UUID REFERENCES content.content_project(id) ON DELETE CASCADE;

ALTER TABLE media.document_asset
    ADD COLUMN IF NOT EXISTS file_path TEXT;

ALTER TABLE media.document_asset
    ADD COLUMN IF NOT EXISTS format VARCHAR(80);

ALTER TABLE media.document_asset
    ADD COLUMN IF NOT EXISTS status VARCHAR(50) NOT NULL DEFAULT 'generated';

ALTER TABLE media.document_asset
    DROP CONSTRAINT IF EXISTS ck_document_asset_status;

ALTER TABLE media.document_asset
    ADD CONSTRAINT ck_document_asset_status
    CHECK (status IN ('planned', 'generated', 'approved', 'published', 'archived', 'failed'));

CREATE INDEX IF NOT EXISTS ix_document_asset_project_id ON media.document_asset(project_id);
CREATE INDEX IF NOT EXISTS ix_document_asset_status ON media.document_asset(status);
CREATE INDEX IF NOT EXISTS ix_document_asset_file_path ON media.document_asset(file_path);
