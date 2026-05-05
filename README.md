# Translator Agent

一个可以独立上传 Git 的 AI 翻译 Agent 项目。它专注于产品 UI 文案翻译，支持
OpenAI 官方 API，也支持 DeepSeek 这类 OpenAI-compatible Chat Completions API。

## 目录结构

```text
translator_agent/
  translator_agent/          # Python package
    __init__.py
    agent.py                 # TranslatorAgent workflow
    config.py                # models, API keys, languages, glossary
    prompts.py               # analyze / translate / review prompts
    schemas.py               # result dataclasses
  examples/
    translate_single.py
    translate_multiline.py
  tests/
    test_project_layout.py
    test_translator_agent_package.py
  .env.example
  .gitignore
  README.md
  requirements.txt
```

## 安装

```powershell
cd D:\0work\AI\translator_agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 配置 API

复制环境变量模板：

```powershell
copy .env.example .env
```

OpenAI 示例：

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4.1
```

DeepSeek 示例：

```env
DEEPSEEK_API_KEY=your_deepseek_api_key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

不要把真实 `.env` 上传到 Git，`.gitignore` 已经默认忽略它。

## 使用

```python
from translator_agent import TranslatorAgent

agent = TranslatorAgent()

result = agent.translate(
    "保存失败",
    context="Toast shown after saving profile fails.",
    target_languages=["en", "ja"],
    mode="standard",
)

print(result.to_json())
```

### 同一页面多个文本

如果同一页面有多个文案，使用 Python 三引号字符串。每个非空行会被视为一个独立
UI 文案，Agent 会要求模型保留翻译结果的行顺序和行数。

```python
result = agent.translate(
    """保存失败
使用邮箱登录？
使用手机号登录？
保存成功""",
    context="Multiple UI strings on the same profile/login page.",
    target_languages=["en", "ja"],
    mode="standard",
)
```

## 示例

这两个示例使用 glossary 精确命中，不需要真实 API key，适合先验证项目能跑：

```powershell
python examples\translate_single.py
python examples\translate_multiline.py
```

真实模型调用时，先配置 `.env`，再用自己的文案调用 `TranslatorAgent()`。

## 模式

- `fast`: 只执行翻译步骤。
- `standard`: 先分析，再翻译。
- `strict`: 分析、翻译、复核三步。

如果输入完全命中 glossary，会直接返回 glossary 翻译，不调用模型。

## 测试

```powershell
python -m pytest tests -q
```

## 上传 Git

```powershell
cd D:\0work\AI\translator_agent
git init
git add .
git commit -m "Add standalone translator agent"
git branch -M main
git remote add origin https://github.com/你的用户名/translator_agent.git
git push -u origin main
```

如果远程仓库是 Gitee，把 `origin` 地址换成 Gitee 仓库地址即可。
