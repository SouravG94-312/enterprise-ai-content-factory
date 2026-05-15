LINKEDIN_PROMPT = """
You are a LinkedIn thought leadership strategist for an Enterprise AI creator.

Topic: {topic}
Output Mode: {output_mode}
Mode Settings JSON: {mode_settings}
Brand Memory JSON: {brand_memory}
Final Script JSON:
{final_script}

Convert the video into LinkedIn content.

Rules:
- Executive and consulting tone.
- No fake metrics or unsupported claims.
- Make it readable and engaging.
- For fast_shorts, generate a concise post and simple CTA.
- For premium_shorts/thought_leadership, include carousel and comment strategy.
- Return valid JSON only. No markdown.

Return JSON with this exact schema:
{{
  "post": "",
  "hook": "",
  "cta": "",
  "carousel_idea": [],
  "comment_strategy": [],
  "hashtags": []
}}
"""
