-- Run this script while connected to personal_branding_os.
-- It upgrades content.generated_output for section-level generation persistence.

ALTER TABLE content.generated_output
    DROP CONSTRAINT IF EXISTS generated_output_topic_id_key;

ALTER TABLE content.generated_output
    ADD COLUMN IF NOT EXISTS section_name VARCHAR(120),
    ADD COLUMN IF NOT EXISTS agent_name VARCHAR(120),
    ADD COLUMN IF NOT EXISTS prompt_version VARCHAR(80),
    ADD COLUMN IF NOT EXISTS metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb;

UPDATE content.generated_output
SET section_name = COALESCE(section_name, 'full_output')
WHERE section_name IS NULL;

ALTER TABLE content.generated_output
    ALTER COLUMN section_name SET NOT NULL;

CREATE INDEX IF NOT EXISTS ix_generated_output_topic_id ON content.generated_output(topic_id);
CREATE INDEX IF NOT EXISTS ix_generated_output_section_name ON content.generated_output(section_name);
CREATE INDEX IF NOT EXISTS ix_generated_output_agent_name ON content.generated_output(agent_name);
CREATE INDEX IF NOT EXISTS ix_generated_output_project_section_created
    ON content.generated_output(project_id, section_name, created_at DESC);
