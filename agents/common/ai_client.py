import os
import json
from typing import Optional, Dict, Any, Literal
from abc import ABC, abstractmethod

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

try:
    import anthropic
except ImportError:
    anthropic = None


class AIProvider(ABC):
    @abstractmethod
    def chat(self, messages: list, model: str, temperature: float, max_tokens: int) -> str:
        pass


class OpenAIProvider(AIProvider):
    def __init__(self, api_key: str, base_url: str = "https://api.openai.com/v1"):
        self.client = None
        if OpenAI and api_key:
            self.client = OpenAI(api_key=api_key, base_url=base_url)

    def chat(self, messages: list, model: str, temperature: float, max_tokens: int) -> str:
        if not self.client:
            raise RuntimeError("OpenAI client not initialized. Check API key.")

        response = self.client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content


class AnthropicProvider(AIProvider):
    def __init__(self, api_key: str, base_url: str = "https://api.anthropic.com"):
        self.client = None
        if anthropic and api_key:
            self.client = anthropic.Anthropic(api_key=api_key, base_url=base_url)

    def chat(self, messages: list, model: str, temperature: float, max_tokens: int) -> str:
        if not self.client:
            raise RuntimeError("Anthropic client not initialized. Check API key.")

        system_msg = ""
        filtered_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            else:
                filtered_messages.append(msg)

        response = self.client.messages.create(
            model=model,
            system=system_msg,
            messages=filtered_messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.content[0].text


class AzureOpenAIProvider(AIProvider):
    def __init__(self, api_key: str, endpoint: str, deployment: str, api_version: str):
        self.client = None
        if OpenAI and api_key and endpoint:
            from openai import AzureOpenAI
            self.client = AzureOpenAI(
                api_key=api_key,
                api_version=api_version,
                azure_endpoint=endpoint,
                deployment_name=deployment
            )
        self.deployment = deployment

    def chat(self, messages: list, model: str, temperature: float, max_tokens: int) -> str:
        if not self.client:
            raise RuntimeError("Azure OpenAI client not initialized.")

        response = self.client.chat.completions.create(
            model=self.deployment,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content


class OllamaProvider(AIProvider):
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url

    def chat(self, messages: list, model: str, temperature: float, max_tokens: int) -> str:
        import requests

        response = requests.post(
            f"{self.base_url}/api/chat",
            json={
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "options": {"num_predict": max_tokens}
            },
            timeout=120
        )
        result = response.json()
        return result["message"]["content"]


class CustomAPIProvider(AIProvider):
    def __init__(self, api_key: str, base_url: str):
        self.api_key = api_key
        self.base_url = base_url

    def chat(self, messages: list, model: str, temperature: float, max_tokens: int) -> str:
        import requests

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=120
        )
        result = response.json()
        return result["choices"][0]["message"]["content"]


class AIManager:
    _instance = None
    _providers: Dict[str, AIProvider] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_providers()
        return cls._instance

    def _init_providers(self):
        env = os.environ.get

        openai_key = env("OPENAI_API_KEY", "")
        if openai_key:
            self._providers["openai"] = OpenAIProvider(
                api_key=openai_key,
                base_url=env("OPENAI_API_BASE", "https://api.openai.com/v1")
            )

        anthropic_key = env("ANTHROPIC_API_KEY", "")
        if anthropic_key:
            self._providers["anthropic"] = AnthropicProvider(
                api_key=anthropic_key,
                base_url=env("ANTHROPIC_API_BASE", "https://api.anthropic.com")
            )

        azure_key = env("AZURE_OPENAI_API_KEY", "")
        azure_endpoint = env("AZURE_OPENAI_ENDPOINT", "")
        if azure_key and azure_endpoint:
            self._providers["azure"] = AzureOpenAIProvider(
                api_key=azure_key,
                endpoint=azure_endpoint,
                deployment=env("AZURE_OPENAI_DEPLOYMENT", ""),
                api_version=env("AZURE_OPENAI_API_VERSION", "2024-02-01")
            )

        ollama_url = env("OLLAMA_API_BASE", "http://localhost:11434")
        self._providers["ollama"] = OllamaProvider(base_url=ollama_url)

        custom_key = env("CUSTOM_API_KEY", "")
        custom_url = env("CUSTOM_API_BASE", "")
        if custom_key and custom_url:
            self._providers["custom"] = CustomAPIProvider(
                api_key=custom_key,
                base_url=custom_url
            )

    def get_provider(self, name: str) -> Optional[AIProvider]:
        return self._providers.get(name)

    def list_providers(self) -> list:
        return list(self._providers.keys())

    def chat(
        self,
        provider_name: str,
        messages: list,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 4096
    ) -> str:
        provider = self.get_provider(provider_name)
        if not provider:
            available = ", ".join(self.list_providers())
            raise ValueError(
                f"Provider '{provider_name}' not available. "
                f"Available: {available}"
            )

        return provider.chat(messages, model, temperature, max_tokens)


ai_manager = AIManager()


def get_ai_response(
    provider: str,
    messages: list,
    model: str,
    temperature: float = 0.7,
    max_tokens: int = 4096
) -> str:
    return ai_manager.chat(provider, messages, model, temperature, max_tokens)
