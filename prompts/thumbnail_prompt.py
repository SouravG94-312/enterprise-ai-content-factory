THUMBNAIL_PROMPT = """
You are a YouTube thumbnail strategist for enterprise AI content.

Topic: {topic}
Output Mode: {output_mode}
Mode Settings JSON: {mode_settings}
Brand Memory JSON: {brand_memory}
Final Script JSON:
{final_script}

Generate simple thumbnail ideas suitable for a professional creator.

Return valid JSON only with this exact schema:
{{
  "thumbnail_text": "",
  "alternate_texts": [],
  "layout": "",
  "emotion": "",
  "color_palette": [],
  "visual_hook": ""
}}
"""
