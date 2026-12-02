"""Claude API credential for local drawing comparisons.

ANTHROPIC_API_KEY in the server environment takes precedence. Otherwise a key
pasted on the comparison page is kept in the same owner-only directory as the
ChatGPT connection (AUTOFIG_AUTH_DIR, default ~/.config/auto-fig). The key never
enters transcripts, run records or exports.
"""
import json
import os
from pathlib import Path


def _path():
    return Path(os.environ.get("AUTOFIG_AUTH_DIR", Path.home() / ".config" / "auto-fig")) / "anthropic.json"


def key():
    env = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if env:
        return env
    try:
        return json.loads(_path().read_text()).get("key") or None
    except (OSError, ValueError):
        return None


def status():
    source = "environment" if os.environ.get("ANTHROPIC_API_KEY", "").strip() else "saved" if key() else None
    stored = key()
    return {"connected": bool(stored), "source": source,
            "hint": ("…" + stored[-4:]) if stored else None}


def client():
    import anthropic
    value = key()
    if not value:
        raise ValueError("Connect a Claude API key on the model comparison page first.")
    return anthropic.Anthropic(api_key=value, max_retries=2)


def save(value):
    import anthropic
    value = value.strip() if isinstance(value, str) else ""
    if not value.startswith("sk-ant-") or len(value) > 400 or any(c.isspace() for c in value):
        raise ValueError("Expected a Claude API key that starts with sk-ant-.")
    # One cheap Models API call proves the key works before it is stored.
    try:
        anthropic.Anthropic(api_key=value, max_retries=0).models.retrieve("claude-opus-5-5")
    except anthropic.AuthenticationError:
        raise ValueError("Anthropic rejected this key.")
    except anthropic.PermissionDeniedError:
        raise ValueError("This key cannot access Claude Opus 5.5.")
    except anthropic.APIConnectionError:
        raise ValueError("Could not reach the Claude API to check the key.")
    path = _path()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as handle:
        json.dump({"key": value}, handle)
    return status()


def disconnect():
    _path().unlink(missing_ok=True)
    return status()
