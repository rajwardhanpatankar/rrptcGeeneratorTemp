import sys
from pathlib import Path

import streamlit as st

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

chat = st.Page(
    "app_pages/chat.py",
    title="Chat",
    icon=":material/chat:",
    help="Ask for test cases for a Jira ticket and review the generated draft.",
)
settings = st.Page(
    "app_pages/settings.py",
    title="Settings",
    icon=":material/settings:",
    help="Configure Jira and local or hosted LLM providers.",
)
page = st.navigation([chat, settings], position="sidebar")
st.title(page.title)
page.run()
