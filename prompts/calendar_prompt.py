CALENDAR_PROMPT = """
You are a content calendar strategist.

Topic: {topic}
Content Type: {content_type}
Output Mode: {output_mode}
Mode Settings JSON: {mode_settings}
Brand Memory JSON: {brand_memory}
Final Script JSON:
{final_script}

Generate a practical publishing and repurposing plan.

Rules:
- For fast_shorts, keep it minimal.
- For premium_shorts and thought_leadership, include content series fit and repurposing.
- For long_form, include long-form publishing and shorts extraction plan.
- Return valid JSON only.

Return valid JSON only with this exact schema:
{{
  "best_day": "",
  "best_time": "",
  "platform_plan": "",
  "follow_up_topics": [],
  "repurposing_strategy": "",
  "content_series_fit": ""
}}
"""
