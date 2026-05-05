from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Language:
    code: str
    name: str


SUPPORTED_LANGUAGES = [
    Language("en", "English"),
    Language("ja", "Japanese"),
    Language("ko", "Korean"),
    Language("fr", "French"),
    Language("es", "Spanish"),
    Language("de", "German"),
    Language("it", "Italian"),
    Language("pt", "Portuguese"),
    Language("ru", "Russian"),
    Language("ar", "Arabic"),
    Language("hi", "Hindi"),
    Language("id", "Indonesian"),
    Language("th", "Thai"),
]

LANGUAGE_INDEX = {language.code: language for language in SUPPORTED_LANGUAGES}
DEFAULT_TARGET_LANGUAGES = [language.code for language in SUPPORTED_LANGUAGES]
DEFAULT_TONE = "natural, concise, product-ready"

DEFAULT_GLOSSARY = {
    "登录": {
        "en": "Sign in",
        "ja": "ログイン",
        "ko": "로그인",
        "fr": "Se connecter",
        "es": "Iniciar sesión",
        "de": "Anmelden",
        "it": "Accedi",
        "pt": "Entrar",
        "ru": "Войти",
        "ar": "تسجيل الدخول",
        "hi": "साइन इन",
        "id": "Masuk",
        "th": "เข้าสู่ระบบ",
    },
    "注册": {
        "en": "Sign up",
        "ja": "新規登録",
        "ko": "회원가입",
        "fr": "S'inscrire",
        "es": "Crear cuenta",
        "de": "Registrieren",
        "it": "Registrati",
        "pt": "Criar conta",
        "ru": "Регистрация",
        "ar": "إنشاء حساب",
        "hi": "साइन अप",
        "id": "Daftar",
        "th": "สมัครสมาชิก",
    },
    "继续": {
        "en": "Continue",
        "ja": "続行",
        "ko": "계속",
        "fr": "Continuer",
        "es": "Continuar",
        "de": "Weiter",
        "it": "Continua",
        "pt": "Continuar",
        "ru": "Продолжить",
        "ar": "متابعة",
        "hi": "जारी रखें",
        "id": "Lanjutkan",
        "th": "ดำเนินการต่อ",
    },
}


def resolve_model_name(explicit_model: str | None = None) -> str:
    deepseek_enabled = os.getenv("DEEPSEEK_API_KEY") or os.getenv("DEEPSEEK_BASE_URL")
    return (
        explicit_model
        or os.getenv("MODEL_NAME")
        or (os.getenv("DEEPSEEK_MODEL") if deepseek_enabled else None)
        or os.getenv("OPENAI_MODEL")
        or "gpt-4.1"
    )


def resolve_base_url(explicit_base_url: str | None = None) -> str | None:
    deepseek_enabled = os.getenv("DEEPSEEK_API_KEY") or os.getenv("DEEPSEEK_BASE_URL")
    return (
        explicit_base_url
        or (os.getenv("DEEPSEEK_BASE_URL") if deepseek_enabled else None)
        or os.getenv("OPENAI_BASE_URL")
    )


def resolve_api_key(
    explicit_api_key: str | None = None,
    explicit_base_url: str | None = None,
) -> str | None:
    if explicit_api_key:
        return explicit_api_key

    base_url = explicit_base_url or resolve_base_url()
    if base_url and "deepseek" in base_url.lower():
        return os.getenv("DEEPSEEK_API_KEY")

    return os.getenv("OPENAI_API_KEY") or os.getenv("DEEPSEEK_API_KEY")


def merge_glossaries(
    custom_glossary: dict[str, dict[str, str]] | None,
) -> dict[str, dict[str, str]]:
    merged = {term: targets.copy() for term, targets in DEFAULT_GLOSSARY.items()}
    if not custom_glossary:
        return merged

    for term, targets in custom_glossary.items():
        merged.setdefault(term, {})
        merged[term].update(targets)
    return merged
