from pathlib import Path

import streamlit as st

from config_store import load_config
from jira_client import JiraClient, JiraClientError, extract_ticket_key
from llm_client import LLMClient, LLMClientError


PROJECT_DIR = Path(__file__).resolve().parents[2]
TEMPLATE_FILE = PROJECT_DIR / "templates" / "testcase_creator.md"


def build_requirements(ticket):
    return (
        "JIRA TICKET: "
        + str(ticket["key"])
        + "\n\nSUMMARY:\n"
        + str(ticket["summary"])
        + "\n\nDESCRIPTION:\n"
        + str(ticket["description"])
        + "\n\nACCEPTANCE CRITERIA:\n"
        + str(ticket["acceptance_criteria"])
    )


def build_prompt(template, ticket):
    return template.replace("[PASTE REQUIREMENTS HERE]", build_requirements(ticket))


st.caption("Enter a request containing a Jira ticket key, for example: create test cases for QA-102")

config = load_config()
provider_labels = {
    "ollama": "Local Ollama (gemma3:1b)",
    "groq": "Groq cloud",
}
default_provider_label = provider_labels.get(config["llm_provider"], provider_labels["ollama"])
selected_provider_label = st.segmented_control(
    "Model",
    options=list(provider_labels.values()),
    default=default_provider_label,
    key="chat_model_provider",
    help="Choose local Ollama or hosted Groq for test-case generation.",
)
selected_provider = "groq" if selected_provider_label == provider_labels["groq"] else "ollama"

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Create test cases for a Jira ticket")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    ticket_key = extract_ticket_key(prompt)
    if not ticket_key:
        response = "Please include a Jira ticket key in the request, for example `QA-102`."
    else:
        config = load_config()
        config["llm_provider"] = selected_provider
        try:
            jira = JiraClient(
                config["jira_url"],
                config["jira_email"],
                config["jira_api_token"],
            )
            ticket = jira.fetch_ticket(ticket_key, config["acceptance_criteria_field"])
            if not TEMPLATE_FILE.exists():
                raise RuntimeError("Test-case template was not found.")
            template = TEMPLATE_FILE.read_text(encoding="utf-8")
            llm_prompt = build_prompt(template, ticket)
            response = LLMClient(config).generate(llm_prompt).strip()
            if not response:
                response = "The selected LLM returned empty output."
        except (JiraClientError, LLMClientError, OSError, RuntimeError) as exc:
            response = f"Unable to generate test cases: {exc}"

    st.session_state.messages.append({"role": "assistant", "content": response})
    with st.chat_message("assistant"):
        st.markdown(response)
