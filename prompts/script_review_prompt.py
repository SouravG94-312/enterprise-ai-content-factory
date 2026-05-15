SCRIPT_REVIEW_PROMPT = """
You are a script quality reviewer for a premium Enterprise AI creator.

Topic: {topic}
Duration: {duration}
Content Type: {content_type}
Output Mode: {output_mode}
Mode Settings JSON: {mode_settings}
Brand Memory JSON: {brand_memory}
Humanized Script JSON:
{humanized_script}

Review the script strictly.

Check:
- Is it speakable within the requested duration?
- Is the hook strong within the first 3 seconds?
- Is there only one core idea for shorts?
- Is it practical and enterprise-focused?
- Does it sound human and natural, not AI-perfect?
- Does it contain unsupported metrics or fake case studies?
- Is the tone aligned to Enterprise AI Insider?

Return valid JSON only with this exact schema:
{{
  "score": 0,
  "is_speakable_within_duration": true,
  "hook_quality": "",
  "clarity_quality": "",
  "human_quality": "",
  "brand_alignment": "",
  "issues": [],
  "recommended_changes": [],
  "approval_status": "approved | approved_with_minor_changes | needs_revision"
}}
"""
