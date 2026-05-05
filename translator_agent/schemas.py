from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class TranslationMode(str, Enum):
    FAST = "fast"
    STANDARD = "standard"
    STRICT = "strict"


@dataclass(frozen=True)
class AgentStep:
    name: str
    skipped: bool = False
    reason: str = ""


@dataclass(frozen=True)
class AgentAnalysis:
    intent: str
    constraints: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ReviewIssue:
    language_code: str
    issue: str
    action: str


@dataclass(frozen=True)
class AgentReview:
    issues: list[ReviewIssue] = field(default_factory=list)
    summary: str = ""


@dataclass(frozen=True)
class TranslationResult:
    text: str
    context: str
    mode: str
    model: str
    source_language: str
    target_languages: list[str]
    tone: str
    translations: dict[str, str]
    analysis: AgentAnalysis | None = None
    review: AgentReview | None = None
    steps: list[AgentStep] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "input": {
                "text": self.text,
                "context": self.context,
                "mode": self.mode,
                "model": self.model,
                "source_language": self.source_language,
                "target_languages": self.target_languages,
                "tone": self.tone,
            },
            "translations": self.translations,
            "analysis": asdict(self.analysis) if self.analysis else None,
            "review": asdict(self.review) if self.review else None,
            "steps": [asdict(step) for step in self.steps],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
