from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from translator_agent import TranslatorAgent


agent = TranslatorAgent(model="unit-test")

result = agent.translate(
    "登录",
    context="Primary button on the login page.",
    target_languages=["en", "ja"],
    glossary={"登录": {"en": "Sign in", "ja": "ログイン"}},
)

print(result.to_json())
