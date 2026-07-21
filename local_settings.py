import json
import os
from pathlib import Path
import tomllib


LOCAL_SECRETS_PATH = Path(__file__).resolve().parent / ".streamlit" / "secrets.toml"


class LocalSettingsError(Exception):
    """Raised when local private settings cannot be read or saved."""


def load_gemini_api_key() -> tuple[str, str]:
    """Return the Gemini API key and where it came from."""
    environment_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if environment_key:
        return environment_key, "环境变量"

    if not LOCAL_SECRETS_PATH.exists():
        return "", ""

    try:
        secrets = tomllib.loads(LOCAL_SECRETS_PATH.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise LocalSettingsError(f"读取本机 API key 失败：{error}") from error

    saved_key = str(secrets.get("GEMINI_API_KEY", "")).strip()
    return saved_key, "本机私密配置" if saved_key else ""


def save_gemini_api_key(api_key: str) -> Path:
    """Save the key locally without placing it in application source code."""
    cleaned_key = api_key.strip()
    if not cleaned_key:
        raise LocalSettingsError("API key 不能为空。")

    try:
        LOCAL_SECRETS_PATH.parent.mkdir(parents=True, exist_ok=True)
        LOCAL_SECRETS_PATH.write_text(
            f"GEMINI_API_KEY = {json.dumps(cleaned_key, ensure_ascii=False)}\n",
            encoding="utf-8",
        )
        LOCAL_SECRETS_PATH.chmod(0o600)
    except OSError as error:
        raise LocalSettingsError(f"保存本机 API key 失败：{error}") from error

    return LOCAL_SECRETS_PATH
