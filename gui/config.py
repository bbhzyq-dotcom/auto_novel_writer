import os
import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Dict, Optional, List


@dataclass
class ProviderConfig:
    api_key: str = ""
    base_url: str = ""
    model: str = ""
    temperature: float = 0.7
    max_tokens: int = 4096

    def is_configured(self) -> bool:
        return bool(self.api_key and self.model)


@dataclass
class AgentAIConfig:
    provider: str = "openai"
    model: str = "gpt-4o"
    temperature: float = 0.7


@dataclass
class WritingConfig:
    words_per_chapter: int = 4000
    batch_size: int = 3
    max_rewrite_count: int = 3
    pass_score_threshold: float = 8.0
    review_weights: Dict[str, float] = None

    def __post_init__(self):
        if self.review_weights is None:
            self.review_weights = {"style": 0.3, "logic": 0.4, "detail": 0.3}


@dataclass
class AppConfig:
    default_provider: str = "openai"
    providers: Dict[str, ProviderConfig] = None
    writer_config: AgentAIConfig = None
    reviewer_config: AgentAIConfig = None
    writing_config: WritingConfig = None

    def __post_init__(self):
        if self.providers is None:
            self.providers = {
                "openai": ProviderConfig(model="gpt-4o"),
                "anthropic": ProviderConfig(model="claude-sonnet-4-20250514"),
                "azure": ProviderConfig(),
                "ollama": ProviderConfig(base_url="http://localhost:11434", model="llama3"),
                "custom": ProviderConfig(),
            }
        if self.writer_config is None:
            self.writer_config = AgentAIConfig(provider="openai", temperature=0.8)
        if self.reviewer_config is None:
            self.reviewer_config = AgentAIConfig(provider="anthropic", temperature=0.3)
        if self.writing_config is None:
            self.writing_config = WritingConfig()


class ConfigManager:
    _instance = None
    _config: AppConfig = None
    _config_path: Path = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        base_dir = Path(__file__).parent.parent.parent
        self._config_path = base_dir / "config.json"
        self._load()

    def _load(self):
        if self._config_path.exists():
            try:
                with open(self._config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self._config = self._from_dict(data)
            except Exception:
                self._config = AppConfig()
        else:
            self._config = AppConfig()

    def _from_dict(self, data: dict) -> AppConfig:
        providers = {}
        for name, pdata in data.get("providers", {}).items():
            providers[name] = ProviderConfig(**pdata)

        writer_data = data.get("writer_config", {})
        reviewer_data = data.get("reviewer_config", {})

        writing_data = data.get("writing_config", {})
        if isinstance(writing_data.get("review_weights"), dict):
            writing_data["review_weights"] = dict(writing_data["review_weights"])

        return AppConfig(
            default_provider=data.get("default_provider", "openai"),
            providers=providers,
            writer_config=AgentAIConfig(**writer_data) if writer_data else AgentAIConfig(),
            reviewer_config=AgentAIConfig(**reviewer_data) if reviewer_data else AgentAIConfig(),
            writing_config=WritingConfig(**writing_data) if writing_data else WritingConfig(),
        )

    def save(self):
        data = {
            "default_provider": self._config.default_provider,
            "providers": {k: asdict(v) for k, v in self._config.providers.items()},
            "writer_config": asdict(self._config.writer_config),
            "reviewer_config": asdict(self._config.reviewer_config),
            "writing_config": {
                **asdict(self._config.writing_config),
                "review_weights": self._config.writing_config.review_weights,
            }
        }
        with open(self._config_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @property
    def config(self) -> AppConfig:
        return self._config

    def get_writer_ai_config(self) -> Dict:
        agent = self._config.writer_config
        provider = self._config.providers.get(agent.provider, ProviderConfig())
        return {
            "provider": agent.provider,
            "model": agent.model or provider.model,
            "temperature": agent.temperature,
            "max_tokens": provider.max_tokens,
            "api_key": provider.api_key,
            "base_url": provider.base_url,
        }

    def get_reviewer_ai_config(self) -> Dict:
        agent = self._config.reviewer_config
        provider = self._config.providers.get(agent.provider, ProviderConfig())
        return {
            "provider": agent.provider,
            "model": agent.model or provider.model,
            "temperature": agent.temperature,
            "max_tokens": provider.max_tokens,
            "api_key": provider.api_key,
            "base_url": provider.base_url,
        }

    def update_provider(self, name: str, config: ProviderConfig):
        self._config.providers[name] = config

    def update_writer_config(self, provider: str, model: str = None, temperature: float = None):
        self._config.writer_config.provider = provider
        if model:
            self._config.writer_config.model = model
        if temperature is not None:
            self._config.writer_config.temperature = temperature

    def update_reviewer_config(self, provider: str, model: str = None, temperature: float = None):
        self._config.reviewer_config.provider = provider
        if model:
            self._config.reviewer_config.model = model
        if temperature is not None:
            self._config.reviewer_config.temperature = temperature

    def update_writing_config(self, **kwargs):
        for key, value in kwargs.items():
            if hasattr(self._config.writing_config, key):
                setattr(self._config.writing_config, key, value)

    def export_config(self) -> str:
        return json.dumps({
            "default_provider": self._config.default_provider,
            "providers": {k: asdict(v) for k, v in self._config.providers.items()},
            "writer_config": asdict(self._config.writer_config),
            "reviewer_config": asdict(self._config.reviewer_config),
            "writing_config": asdict(self._config.writing_config),
        }, ensure_ascii=False, indent=2)

    def import_config(self, json_str: str):
        data = json.loads(json_str)
        self._config = self._from_dict(data)
        self.save()


config_manager = ConfigManager()
