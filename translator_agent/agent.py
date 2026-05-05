from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any

from openai import OpenAI

from .config import (
    DEFAULT_TARGET_LANGUAGES,
    DEFAULT_TONE,
    LANGUAGE_INDEX,
    merge_glossaries,
    resolve_api_key,
    resolve_base_url,
    resolve_model_name,
)
from .prompts import (
    build_analysis_prompt,
    build_review_prompt,
    build_translation_prompt,
)
from .schemas import (
    AgentAnalysis,
    AgentReview,
    AgentStep,
    ReviewIssue,
    TranslationMode,
    TranslationResult,
)


class MissingAPIKeyError(RuntimeError):
    pass


class TranslatorAgent:
    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> None:
        resolved_base_url = resolve_base_url(base_url)
        resolved_api_key = resolve_api_key(api_key, explicit_base_url=resolved_base_url)
        self.model = resolve_model_name(model)
        self.client = (
            OpenAI(api_key=resolved_api_key, base_url=resolved_base_url)
            if resolved_api_key
            else None
        )

    def translate(
        self,
        text: str,
        context: str = "",
        *,
        source_language: str = "Chinese",
        target_languages: Iterable[str] | None = None,
        tone: str = DEFAULT_TONE,
        mode: str | TranslationMode = TranslationMode.STANDARD,
        glossary: dict[str, dict[str, str]] | None = None,
    ) -> TranslationResult:
        cleaned_text = text.strip()
        if not cleaned_text:
            raise ValueError("text must not be empty")

        normalized_targets = self._normalize_target_languages(target_languages)
        normalized_mode = self._normalize_mode(mode)
        merged_glossary = merge_glossaries(glossary)
        context_text = context.strip()

        glossary_translations = self._exact_glossary_match(
            cleaned_text,
            normalized_targets,
            merged_glossary,
        )
        if glossary_translations:
            return TranslationResult(
                text=cleaned_text,
                context=context_text,
                mode=normalized_mode,
                model=self.model,
                source_language=source_language,
                target_languages=normalized_targets,
                tone=tone,
                translations=glossary_translations,
                steps=[AgentStep(name="glossary", reason="exact glossary match")],
            )

        self._ensure_client()

        steps: list[AgentStep] = []
        analysis: AgentAnalysis | None = None

        if normalized_mode in {TranslationMode.STANDARD.value, TranslationMode.STRICT.value}:
            analysis_payload = self._complete_json(
                "analyze",
                build_analysis_prompt(
                    text=cleaned_text,
                    context=context_text,
                    source_language=source_language,
                    target_languages=normalized_targets,
                    tone=tone,
                ),
                temperature=0.1,
            )
            analysis = self._parse_analysis(analysis_payload)
            steps.append(AgentStep(name="analyze"))

        translation_payload = self._complete_json(
            "translate",
            build_translation_prompt(
                text=cleaned_text,
                context=context_text,
                source_language=source_language,
                target_languages=normalized_targets,
                tone=tone,
                glossary=merged_glossary,
                analysis=analysis,
            ),
            temperature=0.2,
        )
        translations = self._parse_translations(translation_payload, normalized_targets)
        steps.append(AgentStep(name="translate"))

        review: AgentReview | None = None
        if normalized_mode == TranslationMode.STRICT.value:
            assert analysis is not None
            review_payload = self._complete_json(
                "review",
                build_review_prompt(
                    text=cleaned_text,
                    context=context_text,
                    source_language=source_language,
                    target_languages=normalized_targets,
                    tone=tone,
                    glossary=merged_glossary,
                    analysis=analysis,
                    translations=translations,
                ),
                temperature=0.0,
            )
            translations = self._parse_translations(review_payload, normalized_targets)
            review = self._parse_review(review_payload)
            steps.append(AgentStep(name="review"))

        return TranslationResult(
            text=cleaned_text,
            context=context_text,
            mode=normalized_mode,
            model=self.model,
            source_language=source_language,
            target_languages=normalized_targets,
            tone=tone,
            translations=translations,
            analysis=analysis,
            review=review,
            steps=steps,
        )

    def _ensure_client(self) -> None:
        if not self.client:
            raise MissingAPIKeyError(
                "Missing API key. Configure OPENAI_API_KEY or DEEPSEEK_API_KEY, "
                "or pass api_key when creating TranslatorAgent."
            )

    def _complete_json(self, step_name: str, prompt: str, temperature: float) -> dict[str, Any]:
        request: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a precise translation agent. Return valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
        }
        if "reasoner" not in self.model:
            request["temperature"] = temperature

        response = self.client.chat.completions.create(**request)
        content = response.choices[0].message.content if response.choices else None
        if not content:
            raise RuntimeError(f"{step_name} returned no content")
        return self._loads_json(content)

    def _loads_json(self, raw_content: str) -> dict[str, Any]:
        cleaned = raw_content.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.removeprefix("```json").removeprefix("```JSON")
            cleaned = cleaned.removeprefix("```").removesuffix("```").strip()
        return json.loads(cleaned)

    def _normalize_target_languages(self, target_languages: Iterable[str] | None) -> list[str]:
        targets = list(target_languages or DEFAULT_TARGET_LANGUAGES)
        if not targets:
            raise ValueError("target_languages must not be empty")

        unknown = [code for code in targets if code not in LANGUAGE_INDEX]
        if unknown:
            raise ValueError(f"unsupported target language codes: {', '.join(unknown)}")
        return targets

    def _normalize_mode(self, mode: str | TranslationMode) -> str:
        value = mode.value if isinstance(mode, TranslationMode) else str(mode)
        allowed = {item.value for item in TranslationMode}
        if value not in allowed:
            raise ValueError(f"unsupported mode: {value}")
        return value

    def _exact_glossary_match(
        self,
        text: str,
        target_languages: list[str],
        glossary: dict[str, dict[str, str]],
    ) -> dict[str, str] | None:
        matched = glossary.get(text)
        if not matched:
            return None

        translations: dict[str, str] = {}
        for code in target_languages:
            value = matched.get(code, "").strip()
            if not value:
                return None
            translations[code] = value
        return translations

    def _parse_analysis(self, payload: dict[str, Any]) -> AgentAnalysis:
        return AgentAnalysis(
            intent=str(payload.get("intent", "")).strip(),
            constraints=self._string_list(payload.get("constraints")),
            risks=self._string_list(payload.get("risks")),
        )

    def _parse_translations(
        self,
        payload: dict[str, Any],
        target_languages: list[str],
    ) -> dict[str, str]:
        raw_translations = payload.get("translations")
        if not isinstance(raw_translations, dict):
            raise ValueError("model response must include translations object")

        translations: dict[str, str] = {}
        missing: list[str] = []
        for code in target_languages:
            value = raw_translations.get(code)
            if not isinstance(value, str) or not value.strip():
                missing.append(code)
                continue
            translations[code] = value.strip()

        if missing:
            raise ValueError(f"model response missing translations: {', '.join(missing)}")
        return translations

    def _parse_review(self, payload: dict[str, Any]) -> AgentReview:
        issues: list[ReviewIssue] = []
        raw_issues = payload.get("issues", [])
        if isinstance(raw_issues, list):
            for item in raw_issues:
                if not isinstance(item, dict):
                    continue
                issues.append(
                    ReviewIssue(
                        language_code=str(item.get("language_code", "")).strip(),
                        issue=str(item.get("issue", "")).strip(),
                        action=str(item.get("action", "")).strip(),
                    )
                )
        return AgentReview(
            issues=issues,
            summary=str(payload.get("summary", "")).strip(),
        )

    def _string_list(self, value: Any) -> list[str]:
        if not isinstance(value, list):
            return []
        return [str(item).strip() for item in value if str(item).strip()]
