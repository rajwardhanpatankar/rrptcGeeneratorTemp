import requests


OLLAMA_MODEL = "gemma3:1b"


class LLMClientError(RuntimeError):
    pass


class LLMClient:
    def __init__(self, config, timeout=120):
        self.config = config
        self.timeout = timeout

    def generate(self, prompt):
        provider = self.config["llm_provider"]
        if provider == "groq":
            return self._groq(prompt)
        if provider == "ollama":
            return self._ollama(prompt)
        raise LLMClientError(f"Unsupported LLM provider: {provider}")

    def _ollama(self, prompt):
        url = f"{self.config['ollama_url']}/api/chat"
        headers = {"Content-Type": "application/json"}
        if self.config.get("ollama_token"):
            headers["Authorization"] = f"Bearer {self.config['ollama_token']}"

        try:
            response = requests.post(
                url,
                json={
                    "model": OLLAMA_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                },
                headers=headers,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise LLMClientError(f"Could not reach Ollama: {exc}") from exc

        if not response.ok:
            raise LLMClientError(f"Ollama returned HTTP {response.status_code}.")
        try:
            content = response.json()["message"]["content"]
        except (ValueError, KeyError, TypeError) as exc:
            raise LLMClientError("Ollama returned an invalid response.") from exc
        return content

    def _groq(self, prompt):
        token = self.config.get("groq_api_token")
        if not token:
            raise LLMClientError("Groq is selected but GROQ_API_TOKEN is not configured.")

        payload = {
            "model": self.config["groq_model"],
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": 4096,
        }
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

        for attempt in range(2):
            try:
                response = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    json=payload,
                    headers=headers,
                    timeout=self.timeout,
                )
            except requests.RequestException as exc:
                raise LLMClientError(f"Could not reach Groq: {exc}") from exc

            if not response.ok:
                raise LLMClientError(f"Groq returned HTTP {response.status_code}.")
            try:
                content = response.json()["choices"][0]["message"]["content"]
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise LLMClientError("Groq returned an invalid response.") from exc
            if content and content.strip():
                return content

        raise LLMClientError("Groq returned empty output twice. Try another Groq model or retry.")
