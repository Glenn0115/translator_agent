from translator_agent import TranslatorAgent
from translator_agent.schemas import AgentStep, TranslationMode


def test_exact_glossary_match_returns_without_model_calls():
    agent = TranslatorAgent(model="unit-test")

    def fail_if_called(*args, **kwargs):
        raise AssertionError("glossary-only request should not call the model")

    agent._complete_json = fail_if_called

    result = agent.translate(
        "登录",
        context="登录页主按钮",
        target_languages=["en", "ja"],
        glossary={"登录": {"en": "Sign in", "ja": "ログイン"}},
    )

    assert result.translations == {"en": "Sign in", "ja": "ログイン"}
    assert result.mode == "standard"
    assert result.steps == [AgentStep(name="glossary", skipped=False, reason="exact glossary match")]
    assert result.to_dict()["input"]["target_languages"] == ["en", "ja"]


def test_fast_mode_uses_single_translation_step():
    agent = TranslatorAgent(model="unit-test", api_key="sk-test")
    calls = []

    def fake_complete_json(step_name, prompt, temperature):
        calls.append((step_name, temperature))
        return {"translations": {"en": "Save failed"}}

    agent._complete_json = fake_complete_json

    result = agent.translate(
        "保存失败",
        context="用户编辑资料后点击保存，接口失败时的 Toast",
        target_languages=["en"],
        mode="fast",
    )

    assert result.translations == {"en": "Save failed"}
    assert result.analysis is None
    assert result.review is None
    assert calls == [("translate", 0.2)]
    assert [step.name for step in result.steps] == ["translate"]


def test_strict_mode_runs_analysis_translation_and_review():
    agent = TranslatorAgent(model="unit-test", api_key="sk-test")
    calls = []

    def fake_complete_json(step_name, prompt, temperature):
        calls.append((step_name, temperature))
        if step_name == "analyze":
            return {
                "intent": "Show a save failure toast.",
                "constraints": ["Keep it short."],
                "risks": ["Avoid blaming the user."],
            }
        if step_name == "translate":
            return {"translations": {"en": "Save failed"}}
        return {
            "translations": {"en": "Could not save"},
            "issues": [{"language_code": "en", "issue": "too abrupt", "action": "softened"}],
            "summary": "Adjusted English tone.",
        }

    agent._complete_json = fake_complete_json

    result = agent.translate(
        "保存失败",
        context="用户编辑资料后点击保存，接口失败时的 Toast",
        target_languages=["en"],
        mode=TranslationMode.STRICT,
    )

    assert result.translations == {"en": "Could not save"}
    assert result.analysis is not None
    assert result.review is not None
    assert result.review.summary == "Adjusted English tone."
    assert calls == [("analyze", 0.1), ("translate", 0.2), ("review", 0.0)]
    assert [step.name for step in result.steps] == ["analyze", "translate", "review"]


def test_multiline_same_page_ui_copy_preserves_lines_in_prompts():
    agent = TranslatorAgent(model="unit-test", api_key="sk-test")
    source_text = """保存失败
使用邮箱登录？
使用手机号登录？
保存成功"""
    prompts = []

    def fake_complete_json(step_name, prompt, temperature):
        prompts.append((step_name, prompt, temperature))
        if step_name == "analyze":
            return {
                "intent": "Translate several UI strings from the same page.",
                "constraints": ["Keep one output line per source line."],
                "risks": ["Do not merge separate UI strings."],
            }
        return {
            "translations": {
                "en": "Save failed\nUse email login?\nUse phone login?\nSaved successfully",
                "ja": "保存に失敗しました\nメールでログインしますか？\n電話番号でログインしますか？\n保存しました",
            }
        }

    agent._complete_json = fake_complete_json

    result = agent.translate(
        source_text,
        context="Multiple UI strings on the same profile/login page.",
        target_languages=["en", "ja"],
        mode="standard",
    )

    assert result.text == source_text
    assert result.translations["en"].splitlines() == [
        "Save failed",
        "Use email login?",
        "Use phone login?",
        "Saved successfully",
    ]
    assert [step.name for step in result.steps] == ["analyze", "translate"]

    for _, prompt, _ in prompts:
        for line in source_text.splitlines():
            assert line in prompt
        assert "Each non-empty source line is a separate UI string" in prompt
        assert "Preserve the source line order and line count" in prompt
