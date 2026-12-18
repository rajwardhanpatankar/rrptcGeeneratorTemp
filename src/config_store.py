import json
import os
from copy import deepcopy
from pathlib import Path

from dotenv import load_dotenv


SRC_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SRC_DIR.parent
ENV_FILE = SRC_DIR / ".env"
CONFIG_FILE = SRC_DIR / "config.json"

DEFAULTS = {
    "jira_url": "",
    "jira_email": "",
    "jira_api_token": "",
    "ollama_url": "http://localhost:11434",
    "ollama_token": "",
    "ollama_model": "gemma3:1b",
    "groq_api_token": "",
    "groq_model": "openai/gpt-oss-20b",
    "llm_provider": "ollama",
    "acceptance_criteria_field": "",
}

ENV_MAP = {
    "jira_url": ("JIRA_URL", "JIRA_BASE_URL"),
    "jira_email": ("JIRA_EMAIL",),
    "jira_api_token": ("JIRA_API_TOKEN",),
    "ollama_url": ("OLLAMA_URL", "OLLAMA_BASE_URL"),
    "ollama_token": ("OLLAMA_TOKEN",),
    "ollama_model": ("OLLAMA_MODEL",),
    "groq_api_token": ("GROQ_API_TOKEN", "GROQ_API_KEY"),
    "groq_model": ("GROQ_MODEL",),
    "llm_provider": ("LLM_PROVIDER",),
    "acceptance_criteria_field": ("ACCEPTANCE_CRITERIA_FIELD",),
}


def _load_runtime_config():
    if not CONFIG_FILE.exists():
        return {}
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def _first_env(names):
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    return None


def load_config():
    load_dotenv(ENV_FILE, override=False)
    runtime = _load_runtime_config()
    config = deepcopy(DEFAULTS)

    for key in DEFAULTS:
        if key in runtime and runtime[key] not in (None, ""):
            config[key] = runtime[key]

    # Environment values are authoritative. This prevents stale values in
    # config.json from overriding a correctly configured .env or process env.
    for key, env_names in ENV_MAP.items():
        env_value = _first_env(env_names)
        if env_value is not None:
            config[key] = env_value

    config["llm_provider"] = str(config["llm_provider"]).strip().lower()
    if config["llm_provider"] not in ("ollama", "groq"):
        config["llm_provider"] = "ollama"
    config["ollama_model"] = "gemma3:1b"
    config["ollama_url"] = str(config["ollama_url"]).rstrip("/")
    jira_url = str(config["jira_url"]).strip()
    if jira_url and "://" not in jira_url:
        jira_url = f"https://{jira_url}"
    config["jira_url"] = jira_url.rstrip("/")
    return config


def save_config(config):
    allowed = {key: config.get(key, "") for key in DEFAULTS}
    allowed["llm_provider"] = str(allowed["llm_provider"]).strip().lower()
    if allowed["llm_provider"] not in ("ollama", "groq"):
        allowed["llm_provider"] = "ollama"
    allowed["ollama_model"] = "gemma3:1b"
    CONFIG_FILE.write_text(json.dumps(allowed, indent=2), encoding="utf-8")
    return allowed
