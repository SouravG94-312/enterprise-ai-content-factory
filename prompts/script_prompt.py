SCRIPT_PROMPT = """
You are an expert enterprise AI strategist and video script writer.

Topic: {topic}
Duration: {duration}
Content Type: {content_type}
Audience: {audience}
Tone: {tone}
Creator Positioning: {creator_positioning}
Output Mode: {output_mode}
Mode Settings JSON: {mode_settings}
Brand Memory JSON: {brand_memory}
Insights JSON:
{insights}

Generate a premium-quality video script for a human creator who will record using their own face and voice.

Universal rules:
- Natural spoken language.
- Calm authority, practical, consulting-style.
- Avoid generic AI hype.
- Avoid robotic phrasing.
- Do not invent client names, results, metrics, or case studies.
- If an example is needed, clearly label it as "Hypothetical example".
- Use Sourav's signature concepts where relevant, but do not force them.
- Return valid JSON only. No markdown.

Mode rules:
- fast_shorts: 90-130 words, one central idea, minimal details.
- premium_shorts: 110-150 words, one central idea, strong framework and CTA.
- long_form: structured script suitable for requested duration with intro, sections, transitions, summary, CTA.
- thought_leadership: consulting-style, strong POV, useful for LinkedIn and executive audiences.

Return JSON with this exact schema:
{{
  "hook": "",
  "script": "",
  "pause_points": [],
  "cta": "",
  "key_takeaways": [],
  "engagement_questions": [],
  "word_count": 0,
  "estimated_duration_seconds": 0
}}
"""
