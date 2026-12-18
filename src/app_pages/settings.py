import streamlit as st

from config_store import load_config, save_config


st.caption("Values are saved locally in src/config.json. Jira and Groq credentials are never displayed after saving.")

config = load_config()

with st.form("settings"):
    jira_url = st.text_input("Jira URL", value=config["jira_url"])
    jira_email = st.text_input("Jira email", value=config["jira_email"])
    jira_api_token = st.text_input("Jira API token", value="", type="password")

    provider = st.selectbox(
        "LLM provider",
        options=["ollama", "groq"],
        index=0 if config["llm_provider"] == "ollama" else 1,
    )
    ollama_url = st.text_input("Ollama URL", value=config["ollama_url"])
    st.text_input("Ollama model", value="gemma3:1b", disabled=True)
    ollama_token = st.text_input("Ollama token (optional)", value="", type="password")
    groq_api_token = st.text_input("Groq API token", value="", type="password")
    groq_model = st.text_input("Groq model", value=config["groq_model"])
    acceptance_field = st.text_input(
        "Jira acceptance-criteria custom field ID (optional)",
        value=config["acceptance_criteria_field"],
    )
    saved = st.form_submit_button("Save settings", width="stretch")

if saved:
    updated = dict(config)
    updated.update(
        {
            "jira_url": jira_url.strip(),
            "jira_email": jira_email.strip(),
            "jira_api_token": jira_api_token or config["jira_api_token"],
            "llm_provider": provider,
            "ollama_url": ollama_url.strip(),
            "ollama_model": "gemma3:1b",
            "ollama_token": ollama_token or config["ollama_token"],
            "groq_api_token": groq_api_token or config["groq_api_token"],
            "groq_model": groq_model.strip(),
            "acceptance_criteria_field": acceptance_field.strip(),
        }
    )
    save_config(updated)
    st.success("Settings saved locally.")

st.subheader("Configuration status")
st.write("Jira URL:", "configured" if config["jira_url"] else "missing")
st.write("Jira email:", "configured" if config["jira_email"] else "missing")
st.write("Jira API token:", "configured" if config["jira_api_token"] else "missing")
st.write("Groq API token:", "configured" if config["groq_api_token"] else "missing")
st.write("Provider:", config["llm_provider"])
