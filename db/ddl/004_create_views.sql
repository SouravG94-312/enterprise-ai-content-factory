-- Run this script while connected to personal_branding_os.

CREATE OR REPLACE VIEW content.v_project_summary AS
SELECT
    p.id AS project_id,
    p.title,
    p.content_type,
    p.status AS project_status,
    p.owner,
    p.created_at,
    p.updated_at,
    bp.creator_name,
    COUNT(DISTINCT go.id) AS generated_output_count,
    COUNT(DISTINCT rf.id) FILTER (WHERE rf.status = 'open') AS open_feedback_count,
    COUNT(DISTINCT va.id) AS visual_asset_count,
    COUNT(DISTINCT vid.id) AS video_asset_count,
    COUNT(DISTINCT doc.id) AS document_asset_count,
    MAX(go.created_at) AS latest_generated_at
FROM content.content_project p
LEFT JOIN branding.brand_profile bp ON bp.id = p.brand_profile_id
LEFT JOIN content.generated_output go ON go.project_id = p.id
LEFT JOIN content.review_feedback rf ON rf.project_id = p.id
LEFT JOIN media.visual_asset va ON va.project_id = p.id
LEFT JOIN media.video_asset vid ON vid.project_id = p.id
LEFT JOIN media.document_asset doc ON doc.project_id = p.id
GROUP BY p.id, bp.creator_name;

CREATE OR REPLACE VIEW content.v_generated_output_latest AS
SELECT
    ranked.id AS generated_output_id,
    ranked.project_id,
    ranked.topic_id,
    ranked.topic,
    ranked.content_type,
    ranked.output_mode,
    ranked.workflow_version,
    ranked.status,
    ranked.payload,
    ranked.json_export_path,
    ranked.created_at,
    ranked.updated_at
FROM (
    SELECT
        go.*,
        ROW_NUMBER() OVER (
            PARTITION BY go.project_id
            ORDER BY go.created_at DESC, go.id DESC
        ) AS output_rank
    FROM content.generated_output go
) ranked
WHERE ranked.output_rank = 1;

CREATE OR REPLACE VIEW workflow.v_project_workflow_status AS
SELECT
    p.id AS project_id,
    p.title,
    p.status AS project_status,
    COUNT(ag.id) AS gate_count,
    COUNT(ag.id) FILTER (WHERE ag.status = 'pending') AS pending_gate_count,
    COUNT(ag.id) FILTER (WHERE ag.status = 'approved') AS approved_gate_count,
    COUNT(ag.id) FILTER (WHERE ag.status = 'rejected') AS rejected_gate_count,
    MAX(we.occurred_at) AS latest_event_at,
    MAX(we.occurred_at) FILTER (WHERE we.status = 'failed') AS latest_failed_event_at,
    CASE
        WHEN COUNT(ag.id) FILTER (WHERE ag.status = 'rejected') > 0 THEN 'blocked'
        WHEN COUNT(we.id) FILTER (WHERE we.status = 'failed') > 0 THEN 'failed'
        WHEN COUNT(ag.id) FILTER (WHERE ag.status = 'pending') > 0 THEN 'waiting_for_approval'
        WHEN COUNT(ag.id) > 0 AND COUNT(ag.id) = COUNT(ag.id) FILTER (WHERE ag.status = 'approved') THEN 'approved'
        ELSE p.status
    END AS workflow_status
FROM content.content_project p
LEFT JOIN workflow.approval_gate ag ON ag.project_id = p.id
LEFT JOIN workflow.workflow_event we ON we.project_id = p.id
GROUP BY p.id;

CREATE OR REPLACE VIEW analytics.v_platform_performance_summary AS
SELECT
    pm.platform,
    p.content_type,
    pm.metric_name,
    COUNT(*) AS metric_record_count,
    COUNT(DISTINCT pm.project_id) AS project_count,
    COUNT(DISTINCT pm.generated_output_id) AS generated_output_count,
    SUM(pm.metric_value) AS total_metric_value,
    AVG(pm.metric_value) AS average_metric_value,
    MIN(pm.metric_value) AS minimum_metric_value,
    MAX(pm.metric_value) AS maximum_metric_value,
    MIN(pm.measured_at) AS first_measured_at,
    MAX(pm.measured_at) AS latest_measured_at
FROM analytics.platform_metric pm
LEFT JOIN content.content_project p ON p.id = pm.project_id
WHERE pm.status = 'active'
GROUP BY pm.platform, p.content_type, pm.metric_name;
