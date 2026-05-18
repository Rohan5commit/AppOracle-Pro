"""
Read/write app configuration for open-source local setup.

Priority: session overrides > environment > .env file > Streamlit secrets.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = PROJECT_ROOT / ".env"
ENV_EXAMPLE_PATH = PROJECT_ROOT / ".env.example"

# Keys exposed in Settings UI
PUBLIC_CONFIG: Dict[str, Dict[str, Any]] = {
    "GROK_API_KEY": {
        "label": "Grok API key",
        "secret": True,
        "help": "From xAI console. Powers AI narratives on Predictions (optional).",
        "placeholder": "xai-...",
    },
    "AI_PROVIDER": {
        "label": "AI provider mode",
        "secret": False,
        "help": "auto = use Grok when key is set; mock = demo data only; grok = require Grok.",
        "options": ["auto", "grok", "mock"],
    },
    "DATABASE_URL": {
        "label": "Database URL",
        "secret": False,
        "help": "Default SQLite needs no install. Use PostgreSQL/MySQL for production.",
        "placeholder": "sqlite:///./apporacle.db",
    },
    "ITUNES_RSS_COUNTRY": {
        "label": "iTunes chart country",
        "secret": False,
        "help": "Two-letter country code for Apple top charts feed.",
        "placeholder": "us",
    },
    "APPLE_RSS_URL": {
        "label": "Apple chart feed URL",
        "secret": False,
        "help": "iTunes top free apps JSON feed (override for custom chart).",
    },
    "APPLE_API_KEY": {
        "label": "Apple API key (optional)",
        "secret": True,
        "help": "Reserved for future App Store Connect integration.",
    },
    "GOOGLE_API_KEY": {
        "label": "Google API key (optional)",
        "secret": True,
        "help": "Reserved for future Play Store integration.",
    },
    "APPFIGURES_API_KEY": {
        "label": "Appfigures API key (optional)",
        "secret": True,
        "help": "Future paid revenue calibration source.",
    },
    "AUTH_ENABLED": {
        "label": "Enable login (experimental)",
        "secret": False,
        "help": "Requires streamlit-authenticator credentials file.",
        "options": ["false", "true"],
    },
}


def _load_streamlit_secret(key: str) -> Optional[str]:
    try:
        import streamlit as st
        if hasattr(st, "secrets") and key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return None


def read_env_file() -> Dict[str, str]:
    """Parse .env into a flat dict (no quotes handling for multiline)."""
    if not ENV_PATH.is_file():
        return {}
    result: Dict[str, str] = {}
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        result[key.strip()] = value.strip().strip('"').strip("'")
    return result


def get(key: str, default: str = "") -> str:
    """Get config value with override priority."""
    try:
        import streamlit as st
        overrides = st.session_state.get("app_config_overrides", {})
        if key in overrides and overrides[key] is not None:
            val = str(overrides[key]).strip()
            if val:
                return val
    except Exception:
        pass

    env_val = os.getenv(key)
    if env_val is not None and str(env_val).strip():
        return str(env_val).strip()

    secret_val = _load_streamlit_secret(key)
    if secret_val:
        return secret_val

    file_val = read_env_file().get(key)
    if file_val:
        return file_val

    return default


def apply_to_environment(updates: Dict[str, str]) -> None:
    """Push config into os.environ and reload dotenv."""
    for key, value in updates.items():
        if value is None:
            continue
        os.environ[key] = str(value).strip()
    load_dotenv(ENV_PATH, override=True)


def save_env_file(updates: Dict[str, str]) -> Path:
    """
    Merge updates into .env (create from .env.example if missing).
    Returns path to .env.
    """
    if not ENV_PATH.is_file():
        if ENV_EXAMPLE_PATH.is_file():
            ENV_PATH.write_text(ENV_EXAMPLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            ENV_PATH.write_text("", encoding="utf-8")

    lines = ENV_PATH.read_text(encoding="utf-8").splitlines()
    existing_keys = set()
    new_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            new_lines.append(line)
            continue
        key, sep, _ = line.partition("=")
        key = key.strip()
        if key in updates:
            new_lines.append(f"{key}={updates[key]}")
            existing_keys.add(key)
        else:
            new_lines.append(line)

    for key, value in updates.items():
        if key not in existing_keys:
            new_lines.append(f"{key}={value}")

    ENV_PATH.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    apply_to_environment(updates)
    return ENV_PATH


def mask_secret(value: str, show: int = 4) -> str:
    if not value:
        return "(not set)"
    if len(value) <= show * 2:
        return "•" * len(value)
    return value[:show] + "•" * (len(value) - show * 2) + value[-show:]


def config_status() -> Dict[str, Any]:
    """Summary for Settings / lineage UI."""
    grok = get("GROK_API_KEY", "")
    return {
        "env_file_exists": ENV_PATH.is_file(),
        "env_path": str(ENV_PATH),
        "grok_configured": bool(grok) and grok not in ("your_grok_api_key_here", ""),
        "ai_provider": get("AI_PROVIDER", "auto"),
        "database_url": get("DATABASE_URL", "sqlite:///./apporacle.db"),
    }
