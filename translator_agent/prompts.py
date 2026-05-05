from __future__ import annotations

import json

from .config import LANGUAGE_INDEX
from .schemas import AgentAnalysis


def _format_languages(target_languages: list[str]) -> str:
    return "\n".join(
        f"- {code}: {LANGUAGE_INDEX[code].name}"
        for code in target_languages
    )


def _translation_schema(target_languages: list[str]) -> str:
    body = ",\n".join(f'    "{code}": "string"' for code in target_languages)
    return f"""
Return exactly this JSON shape:
{{
  "translations": {{
{body}
  }}
}}
No extra keys.
""".strip()


def _multiline_source_instructions(text: str) -> str:
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) <= 1:
        return ""

    return """
Multiline source text instructions:
- Each non-empty source line is a separate UI string from the same page or flow.
- Preserve the source line order and line count in every translation value.
- Do not merge separate source lines into one sentence or add extra translated lines.
""".strip()


def build_analysis_prompt(
    text: str,
    context: str,
    source_language: str,
    target_languages: list[str],
    tone: str,
) -> str:
    return f"""
Analyze this source text before translation.

Source language: {source_language}
Source text: {text}
{_multiline_source_instructions(text)}
Context: {context or "No extra context"}
Target languages:
{_format_languages(target_languages)}
Tone/style: {tone}

Return exactly this JSON shape:
{{
  "intent": "string",
  "constraints": ["string"],
  "risks": ["string"]
}}
No extra keys. Return only a valid JSON object.
""".strip()


def build_translation_prompt(
    text: str,
    context: str,
    source_language: str,
    target_languages: list[str],
    tone: str,
    glossary: dict[str, dict[str, str]],
    analysis: AgentAnalysis | None,
) -> str:
    analysis_text = json.dumps(analysis.__dict__, ensure_ascii=False, indent=2) if analysis else "None"
    glossary_text = json.dumps(glossary, ensure_ascii=False, indent=2) if glossary else "{}"
    return f"""
Translate the source text into the requested languages.

Source language: {source_language}
Source text: {text}
{_multiline_source_instructions(text)}
Context: {context or "No extra context"}
Target languages:
{_format_languages(target_languages)}
Tone/style: {tone}
Analysis:
{analysis_text}
Glossary:
{glossary_text}

Rules:
- Preserve placeholders, numbers, symbols, product names, and variables.
- Use glossary translations when the source term exactly matches.
- Prefer natural product copy over literal translation.
- Return every requested language and only requested languages.

{_translation_schema(target_languages)}

Return only a valid JSON object.
""".strip()


def build_review_prompt(
    text: str,
    context: str,
    source_language: str,
    target_languages: list[str],
    tone: str,
    glossary: dict[str, dict[str, str]],
    analysis: AgentAnalysis,
    translations: dict[str, str],
) -> str:
    return f"""
Review and improve these translations.

Source language: {source_language}
Source text: {text}
{_multiline_source_instructions(text)}
Context: {context or "No extra context"}
Target languages:
{_format_languages(target_languages)}
Tone/style: {tone}
Analysis:
{json.dumps(analysis.__dict__, ensure_ascii=False, indent=2)}
Glossary:
{json.dumps(glossary, ensure_ascii=False, indent=2)}
Translations:
{json.dumps(translations, ensure_ascii=False, indent=2)}

Strict review rules:
- Fix semantic drift, missing intent, inconsistent tone, and awkward product copy.
- Preserve placeholders, numbers, symbols, product names, and variables.
- Enforce exact glossary matches when applicable.
- Keep translations concise enough for product UI when context indicates UI copy.
- Return every requested language and only requested languages.

Return exactly this JSON shape:
{{
  "translations": {{
{",".join(chr(10) + f'    "{code}": "string"' for code in target_languages)}
  }},
  "issues": [
    {{
      "language_code": "en",
      "issue": "string",
      "action": "string"
    }}
  ],
  "summary": "string"
}}
No extra keys. Return only a valid JSON object.
""".strip()
