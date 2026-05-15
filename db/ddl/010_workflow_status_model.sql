-- Run this script while connected to personal_branding_os.

ALTER TABLE content.content_project
    DROP CONSTRAINT IF EXISTS ck_content_project_status;

ALTER TABLE content.content_project
    ADD CONSTRAINT ck_content_project_status
    CHECK (
        status IN (
            'draft',
            'generating',
            'review',
            'approved',
            'published',
            'archived',
            'failed',
            'topic_created',
            'content_generated',
            'script_review',
            'script_approved',
            'image_prompts_generated',
            'image_prompts_approved',
            'images_generated_or_uploaded',
            'raw_video_uploaded',
            'video_processing',
            'final_video_ready',
            'final_video_approved',
            'documents_generated',
            'publishing_package_ready',
            'analytics_available'
        )
    );
