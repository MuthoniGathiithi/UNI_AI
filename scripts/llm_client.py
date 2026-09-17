"""
Talk to the AI model that writes the answers.

Ollama and most hosted services share the same OpenAI-style API, so one small
client covers both. See .env.example for the settings.
"""

import os

import requests


class ModelError(Exception):
    """The model could not answer. The message is safe to show to a student."""


class LLMClient:
    def __init__(
        self, url: str | None = None, model: str | None = None, api_key: str | None = None
    ):
        url = url or os.environ.get("UNI_AI_MODEL_URL") or "http://localhost:11434/v1"
        self.url = url.rstrip("/")
        self.model = model or os.environ.get("UNI_AI_MODEL") or "llama3.1:8b"
        api_key = api_key or os.environ.get("UNI_AI_API_KEY")
        self.headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}

    def is_available(self) -> bool:
        """True if the service answers, so the app knows whether to offer written answers."""
        try:
            return requests.get(f"{self.url}/models", headers=self.headers, timeout=3).ok
        except requests.RequestException:
            return False

    def chat(self, messages: list[dict], temperature: float = 0.3, max_tokens: int = 900) -> str:
        """Send the messages and return the reply."""
        try:
            response = requests.post(
                f"{self.url}/chat/completions",
                headers=self.headers,
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
                timeout=300,
            )
        except requests.Timeout as error:
            raise ModelError("The AI model took too long to answer.") from error
        except requests.RequestException as error:
            raise ModelError("The AI model could not be reached.") from error

        if response.status_code == 404:
            raise ModelError(f"The AI service does not have the model {self.model}.")
        if response.status_code in (401, 403):
            raise ModelError("The AI service did not accept the key.")
        if not response.ok:
            raise ModelError(f"The AI service returned error {response.status_code}.")
        try:
            answer = response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise ModelError("The AI service sent a reply that could not be read.") from error
        if not answer or not answer.strip():
            raise ModelError("The AI model sent an empty answer.")
        return answer.strip()
