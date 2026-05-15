-- Run this script while connected to personal_branding_os.
-- Adds latest-version tracking for section-level generated outputs.

ALTER TABLE content.generated_output
    ADD COLUMN IF NOT EXISTS is_latest BOOLEAN NOT NULL DEFAULT TRUE;

WITH ranked AS (
    SELECT
        id,
        ROW_NUMBER() OVER (
            PARTITION BY project_id, section_name
            ORDER BY created_at DESC, id DESC
        ) AS version_rank
    FROM content.generated_output
)
UPDATE content.generated_output go
SET is_latest = (ranked.version_rank = 1)
FROM ranked
WHERE ranked.id = go.id;

CREATE INDEX IF NOT EXISTS ix_generated_output_is_latest ON content.generated_output(is_latest);
CREATE INDEX IF NOT EXISTS ix_generated_output_project_section_latest
    ON content.generated_output(project_id, section_name, is_latest, created_at DESC);
