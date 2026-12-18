import requests


OLLAMA_MODEL = "gemma3:1b"
TABLE_HEADER = "| Test ID | Description | Pre-conditions | Steps | Expected Result | Priority |"
TABLE_SEPARATOR = "|---|---|---|---|---|---|"
TABLE_INSTRUCTION = (
    "Return ONLY the markdown table requested by the template. "
    "Use exactly these headers: | Test ID | Description | Pre-conditions | "
    "Steps | Expected Result | Priority |. "
    "Do not add prose, code fences, headings, notes, or explanations."
)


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

        content = self._ollama_chat(
            url,
            headers,
            [
                {"role": "system", "content": TABLE_INSTRUCTION},
                {"role": "user", "content": prompt},
            ],
        )
        if self._has_required_table(content):
            return content

        repair_prompt = (
            "Convert the following model output into ONLY the exact markdown table "
            "described below. Preserve requirements and do not invent behavior.\n\n"
            f"{TABLE_HEADER}\n{TABLE_SEPARATOR}\n\n"
            "Source output:\n"
            f"{content}"
        )
        repaired = self._ollama_chat(
            url,
            headers,
            [
                {"role": "system", "content": TABLE_INSTRUCTION},
                {"role": "user", "content": repair_prompt},
            ],
        )
        if self._has_required_table(repaired):
            return repaired
        return self._table_fallback(content)

    def _ollama_chat(self, url, headers, messages):
        try:
            response = requests.post(
                url,
                json={
                    "model": OLLAMA_MODEL,
                    "messages": messages,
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

    @staticmethod
    def _has_required_table(content):
        if not content:
            return False
        lines = [line.strip() for line in content.splitlines()]
        normalized_header = "|".join(part.strip() for part in TABLE_HEADER.strip("|").split("|"))
        for index, line in enumerate(lines):
            if "|" not in line:
                continue
            normalized_line = "|".join(part.strip() for part in line.strip("|").split("|"))
            if normalized_line == normalized_header and index + 1 < len(lines):
                return "---" in lines[index + 1]
        return False

    @staticmethod
    def _table_fallback(content):
        description = " ".join((content or "Not specified").split())
        description = description.replace("|", "\\|")
        if len(description) > 1500:
            description = description[:1497] + "..."
        return (
            f"{TABLE_HEADER}\n"
            f"{TABLE_SEPARATOR}\n"
            f"| TC-001 | {description or 'Not specified'} | Not specified | "
            "Not specified | Not specified | Low |"
        )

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
