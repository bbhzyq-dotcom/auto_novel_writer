import os
import yaml
from pathlib import Path
from typing import Any


def load_env():
    env_path = Path(__file__).parent.parent.parent / ".env"
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    os.environ[key.strip()] = value.strip()


class Config:
    _instance = None
    _config: dict = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            load_env()
            cls._instance._load_config()
        return cls._instance

    def _load_config(self):
        config_path = Path(__file__).parent.parent.parent / "config.yaml"
        if config_path.exists():
            with open(config_path, 'r') as f:
                self._config = yaml.safe_load(f)
        else:
            self._config = self._default_config()

    def _default_config(self) -> dict:
        return {
            "app": {"host": "0.0.0.0", "port": 3000},
            "python_agent": {"host": "localhost", "port": 8000},
            "writing": {
                "words_per_chapter": {"min": 3000, "max": 5000, "target": 4000},
                "batch_size": 3,
                "max_rewrite_count": 3,
                "pass_score_threshold": 8.0
            },
            "review": {"weights": {"style": 0.3, "logic": 0.4, "detail": 0.3}},
            "rag": {
                "database": "storage/rag/novel.db",
                "top_k": 5,
                "chunk_size": 500,
                "embedding_model": "sentence-transformers/all-MiniLM-L6-v2"
            },
            "ai": {
                "model": "gpt-4o",
                "temperature": 0.8,
                "max_tokens": 4096
            }
        }

    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
            if value is None:
                return default
        return value

    def get_ai_config(self, agent: str) -> dict:
        suffix = agent.upper()
        provider = os.environ.get(f"{suffix}_AI_PROVIDER", os.environ.get("DEFAULT_AI_PROVIDER", "openai"))
        model = os.environ.get(f"{suffix}_MODEL", self.ai.get("model", "gpt-4o"))
        temperature = float(os.environ.get(f"{suffix}_TEMPERATURE", self.ai.get("temperature", 0.7)))
        max_tokens = self.ai.get("max_tokens", 4096)

        return {
            "provider": provider,
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

    @property
    def app(self) -> dict:
        return self._config.get("app", {})

    @property
    def python_agent(self) -> dict:
        return self._config.get("python_agent", {})

    @property
    def writing(self) -> dict:
        return self._config.get("writing", {})

    @property
    def review(self) -> dict:
        return self._config.get("review", {})

    @property
    def rag(self) -> dict:
        return self._config.get("rag", {})

    @property
    def ai(self) -> dict:
        return self._config.get("ai", {})


config = Config()
