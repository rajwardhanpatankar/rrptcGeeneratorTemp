import re

import requests


TICKET_KEY_PATTERN = re.compile(r"\b[A-Z][A-Z0-9]*-\d+\b")


def extract_ticket_key(text):
    if not text:
        return None
    match = TICKET_KEY_PATTERN.search(text.upper())
    return match.group(0) if match else None


def adf_to_text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        return "\n".join(part for part in (adf_to_text(item) for item in value) if part)
    if not isinstance(value, dict):
        return str(value).strip()

    node_type = value.get("type")
    content = value.get("content")
    pieces = [adf_to_text(content)] if content is not None else []
    text = value.get("text")
    if text:
        pieces.append(str(text))

    if node_type in ("paragraph", "heading", "bulletList", "orderedList", "listItem"):
        return "\n".join(piece for piece in pieces if piece)
    if node_type == "hardBreak":
        return "\n"
    return "\n".join(piece for piece in pieces if piece)


def normalize_text(value):
    text = adf_to_text(value)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


class JiraClientError(RuntimeError):
    pass


class JiraClient:
    def __init__(self, base_url, email, api_token, timeout=30):
        if not base_url or not email or not api_token:
            raise JiraClientError("Jira URL, email, and API token must be configured.")
        base_url = str(base_url).strip()
        if "://" not in base_url:
            base_url = f"https://{base_url}"
        self.base_url = base_url.rstrip("/")
        self.email = email
        self.api_token = api_token
        self.timeout = timeout

    def fetch_ticket(self, ticket_key, acceptance_field=""):
        if not TICKET_KEY_PATTERN.fullmatch(ticket_key or ""):
            raise JiraClientError("Invalid Jira ticket key.")

        fields = "summary,description"
        if acceptance_field:
            fields += "," + acceptance_field
        url = f"{self.base_url}/rest/api/3/issue/{ticket_key}"

        try:
            response = requests.get(
                url,
                params={"fields": fields},
                auth=(self.email, self.api_token),
                headers={"Accept": "application/json"},
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise JiraClientError(f"Could not reach Jira: {exc}") from exc

        if response.status_code == 401:
            raise JiraClientError("Jira authentication failed. Check the Jira email and API token.")
        if response.status_code == 403:
            raise JiraClientError("Jira denied access to this ticket.")
        if response.status_code == 404:
            raise JiraClientError(f"Jira ticket {ticket_key} was not found.")
        if not response.ok:
            raise JiraClientError(f"Jira returned HTTP {response.status_code}.")

        try:
            payload = response.json()
            fields_payload = payload.get("fields") or {}
        except (ValueError, AttributeError) as exc:
            raise JiraClientError("Jira returned an invalid response.") from exc

        acceptance = ""
        if acceptance_field:
            acceptance = normalize_text(fields_payload.get(acceptance_field))

        return {
            "key": payload.get("key", ticket_key),
            "summary": normalize_text(fields_payload.get("summary")) or "Not specified",
            "description": normalize_text(fields_payload.get("description")) or "Not specified",
            "acceptance_criteria": acceptance or "Not specified",
        }
