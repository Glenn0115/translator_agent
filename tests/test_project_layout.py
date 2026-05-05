from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_project_has_standalone_files():
    expected_files = [
        ".env.example",
        ".gitignore",
        "README.md",
        "requirements.txt",
        "examples/translate_single.py",
        "examples/translate_multiline.py",
        "translator_agent/__init__.py",
        "translator_agent/agent.py",
        "translator_agent/config.py",
        "translator_agent/prompts.py",
        "translator_agent/schemas.py",
    ]

    missing = [
        relative_path
        for relative_path in expected_files
        if not (PROJECT_ROOT / relative_path).is_file()
    ]

    assert missing == []
