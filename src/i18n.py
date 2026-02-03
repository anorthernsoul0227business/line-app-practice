"""多言語対応モジュール"""
import json
from pathlib import Path

SUPPORTED_LANGUAGES = ['ja', 'en', 'zh', 'ko']
DEFAULT_LANGUAGE = 'ja'

# ユーザーごとの言語設定を保持（実運用ではDBを使用）
user_languages: dict[str, str] = {}

# 言語ファイルのキャッシュ
_translations: dict[str, dict] = {}


def load_translations() -> None:
    """すべての言語ファイルを読み込む"""
    locales_dir = Path(__file__).parent.parent / 'locales'
    for lang in SUPPORTED_LANGUAGES:
        file_path = locales_dir / f'{lang}.json'
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                _translations[lang] = json.load(f)


def get_user_language(user_id: str) -> str:
    """ユーザーの言語設定を取得"""
    return user_languages.get(user_id, DEFAULT_LANGUAGE)


def set_user_language(user_id: str, language: str) -> bool:
    """ユーザーの言語設定を変更"""
    if language in SUPPORTED_LANGUAGES:
        user_languages[user_id] = language
        return True
    return False


def t(key: str, user_id: str, **kwargs) -> str:
    """翻訳テキストを取得"""
    lang = get_user_language(user_id)

    if not _translations:
        load_translations()

    text = _translations.get(lang, {}).get(key, key)

    if kwargs:
        text = text.format(**kwargs)

    return text


def get_language_name(lang_code: str) -> str:
    """言語コードから言語名を取得"""
    names = {
        'ja': '日本語',
        'en': 'English',
        'zh': '中文',
        'ko': '한국어'
    }
    return names.get(lang_code, lang_code)
