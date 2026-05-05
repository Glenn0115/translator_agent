from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from translator_agent import TranslatorAgent


agent = TranslatorAgent(model="unit-test")

source_text = """保存失败
使用邮箱登录？
使用手机号登录？
保存成功"""

result = agent.translate(
    source_text,
    context="Multiple UI strings on the same profile/login page.",
    target_languages=["en", "ja"],
    glossary={
        source_text: {
            "en": "Save failed\nUse email login?\nUse phone login?\nSaved successfully",
            "ja": "保存に失敗しました\nメールでログインしますか？\n電話番号でログインしますか？\n保存しました",
        }
    },
)

print(result.to_json())
