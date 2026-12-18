# Jira Test Case Generator — Implementation Plan

## Objective

Build a small internal two-screen Streamlit application that:

1. Accepts a natural-language request containing a Jira ticket key.
2. Fetches the ticket summary, description, and acceptance criteria from Jira.
3. Loads a local test-case prompt template.
4. Generates test cases with local Ollama (`gemma3:1b`) by default.
5. Falls back to Groq only when Ollama is unavailable or the user explicitly selects Groq.
6. Displays the result in a ChatGPT-style chat screen.

This is an internal productivity tool, not a production SaaS application. The implementation should use minimal dependencies and avoid unnecessary abstractions.

## Confirmed Inputs and Constraints

- Jira URL, Jira email ID, Jira API token, provider choice, and Groq API key will be supplied through a `.env` file and/or the Settings screen.
- Ollama endpoint: `http://localhost:11434`
- Ollama model: `gemma3:1b`
- The model is already installed; the application must not pull or download it.
- Groq must not be called unless Ollama is unavailable or the user explicitly selects Groq.
- Credentials must not be hardcoded or committed.
- The existing [testcase_creator.md](/C:/Users/patan/Desktop/Study/Study%2021%20day%20coed/AI/AITESTBLUEPRINT/Chapter_03_TC_Generator/templates/testcase_creator.md) template is the starting point.

## Proposed Project Layout

The application source will live in `src/`, with the existing template directory retained at the project root:

```text
Chapter_03_TC_Generator/
├── .env                       # Local-only credentials/configuration supplied by the user
├── .env.example               # Safe variable-name template; no real values
├── .gitignore                 # Excludes .env and local credential/configuration files
├── plan.md
├── requirements.txt
├── templates/
│   └── testcase_creator.md
└── src/
    ├── app.py                 # Chat screen and end-to-end request flow
    ├── config_store.py        # Environment/config read and write operations
    ├── jira_client.py         # Jira REST integration
    ├── llm_client.py          # Ollama/Groq selection and fallback
    └── pages/
        └── settings.py        # Settings screen
```

The exact requested module names will be retained. Streamlit can execute the app with:

```powershell
cd <repository>/Chapter_03_TC_Generator
streamlit run src/app.py
```

If local Streamlit multipage behavior requires it, `src/pages/settings.py` may be moved/registered according to the installed Streamlit conventions, but the settings module and two-screen behavior remain unchanged.

## Configuration and Credential Plan

The `.env` file will be treated as optional bootstrap configuration. The application should support these variable names, subject to final `.env` keys provided:

- `JIRA_BASE_URL`
- `JIRA_EMAIL`
- `JIRA_API_TOKEN`
- `LLM_PROVIDER`
- `GROQ_API_KEY`
- `OLLAMA_BASE_URL`
- `OLLAMA_MODEL`

Recommended defaults:

- `LLM_PROVIDER=ollama`
- `OLLAMA_BASE_URL=http://localhost:11434`
- `OLLAMA_MODEL=gemma3:1b`

Configuration behavior:

1. Read safe defaults and environment variables through `config_store.py`.
2. Allow Settings to show/edit non-secret fields and masked secret fields.
3. Persist Settings changes locally. SQLite or a protected JSON file may be used; SQLite is preferable if secret-at-rest protection is available in the runtime, but neither should be treated as encryption.
4. Precedence should be: saved Settings value if explicitly set, otherwise `.env`, otherwise safe default.
5. Never print, log, or include credential values in prompts, exceptions, screenshots, generated plans, or source control.
6. Exclude `.env`, SQLite/config files containing secrets, and environment backups through `.gitignore`.
7. `.env.example` will contain names/placeholders only.

The implementation will not claim to securely encrypt local secrets unless OS-backed encryption or a secret store is actually integrated. For this internal app, document that the machine/user account must be trusted and access should be restricted.

## Two Screens

### 1. Chat (`src/app.py`)

- ChatGPT-style message history.
- Text input and Send button.
- `QA-102`-style ticket key extraction from natural language.
- Clear feedback for missing/invalid ticket keys, Jira configuration problems, Ollama/Groq availability problems, and unexpected API errors.
- Keep successful response markdown in the chat history.
- Use `st.session_state` for UI history and avoid rewriting conversation history into local credential storage.

### 2. Settings (`src/pages/settings.py`)

- Jira base URL.
- Jira email ID.
- Jira API token (password/masked field).
- Provider choice: Ollama or Groq.
- Groq API key (password/masked field).
- Ollama endpoint/model display or edit fields if implemented.
- Save button and non-secret status/result feedback.
- A provider health/status check may be included if it can be implemented without downloading models or making unnecessary hosted calls.

## End-to-End Data Flow

```text
User request
  -> extract Jira key
  -> load configuration
  -> Jira REST request (basic auth: Jira email + API token)
  -> normalize summary, description, acceptance criteria
  -> load templates/testcase_creator.md
  -> merge/replace template requirements section
  -> Ollama request, unless explicit provider choice is Groq
  -> on Ollama failure and automatic fallback enabled: Groq request
  -> validate/render assistant markdown in Chat screen
```

Jira's response/ADF format must be handled deliberately: extract normal text from Atlassian Document Format fields where present and preserve plain-text fields. Acceptance criteria should come from an expected Jira custom field if configured in the environment, or a documented fallback field/name; no custom-field assumption should be silently invented. Jira's ticket key, summary, description, and acceptance criteria used in the prompt must be based on returned data.

If a Jira response is missing a description or acceptance criteria, send `"Not specified"` for that portion rather than inventing requirements, in line with the template.

## Module Responsibilities

### `config_store.py`

- Read `.env`/environment values.
- Read/write local settings.
- Apply precedence and defaults.
- Mask or avoid exposing stored secret values.
- Keep credential values out of logs.

### `jira_client.py`

- Construct Jira REST URLs safely.
- Authenticate with Jira email + API token.
- Fetch issue/ticket fields.
- Convert Jira text/ADF to plain text.
- Normalize a small internal ticket object/dictionary.
- Surface timeout, authentication, permission, not-found, and configuration errors distinctly.

### `llm_client.py`

- Default to Ollama.
- Call Ollama's local chat/generate API at the configured endpoint and model.
- Explicit Groq selection calls Groq.
- Automatic Groq fallback occurs only if Ollama is unavailable/fails and fallback is enabled.
- Do not call Groq for routine Ollama validation if Ollama works.
- Normalize provider responses and return provider/error context.
- Do not persist or print prompts containing secrets.

### `app.py`

- Own only Streamlit page/UI and orchestrate the three integration modules.
- Extract Jira keys with a bounded, clear pattern.
- Load the template from `../templates/testcase_creator.md` when run from `src/app.py`.
- Merge ticket requirements into the template without changing template output rules.
- Render LLM output as markdown.

### `pages/settings.py`

- Render and save the Settings screen.
- Avoid password-field values appearing in the default Streamlit rerun payload/log.
- Confirm saves without echoing credentials.

## Provider/Fallback Rules

- **Default:** Ollama `gemma3:1b`.
- **Explicit Ollama:** no Groq call.
- **Explicit Groq:** call Groq directly; no Ollama call.
- **Automatic fallback:** if Ollama is unavailable or fails and fallback is enabled, call Groq once.
- No automatic fallback from Groq to Ollama unless explicitly configured.
- Ollama availability checks must not pull or download a model.
- Groq is unavailable if no key is configured.

## Template Integration

The existing template requires exactly a markdown table and a `[PASTE REQUIREMENTS HERE]` block. The implementation should:

1. Read the template file.
2. Replace `[PASTE REQUIREMENTS HERE]` with a clearly structured ticket summary/description/acceptance-criteria block.
3. Keep the template's output constraints intact.
4. Validate/attempt to repair only presentation-level issues if necessary; do not silently claim that malformed model output is valid.

## Dependencies

The initial `requirements.txt` should contain only needed packages, for example:

- `streamlit`
- HTTP/request client (prefer `requests`)
- `.env` loader (prefer `python-dotenv`)
- Groq SDK only if direct SDK integration is chosen

Versions should be selected based on the available Python runtime and installed packages. No credentials belong in `requirements.txt`.

## Implementation Sequence

Implementation should wait for explicit approval, then proceed one module at a time:

1. Create `.gitignore`, `.env.example`, project constants, and dependencies.
2. Implement `config_store.py`; verify with temporary non-secret test values and no real credentials.
3. Implement `jira_client.py`; verify with mocked Jira responses, then optionally a user-provided test ticket.
4. Implement `llm_client.py`; verify Ollama first with mocked/local availability checks and Groq behind explicit opt-in.
5. Implement `pages/settings.py`; verify saving/loading with disposable test values.
6. Implement `app.py`; verify ticket-key extraction and template rendering.
7. Integrate Jira → template → LLM → chat using one end-to-end test flow.
8. Add focused error handling and user-facing states.

No module should be considered complete until its smallest relevant behavior is verified.

## Testing Plan

- Unit-test ticket-key extraction for normal and malformed chat text.
- Unit-test Jira plain-text/ADF conversion and missing-field handling.
- Unit-test template replacement and preservation of output instructions.
- Mock Jira success, 401/403, 404, timeout, malformed payload, and missing configuration.
- Mock Ollama success and connection/API failure.
- Mock explicit Groq selection and automatic Ollama fallback.
- Verify Groq is never called in Ollama-success or explicit-Ollama cases.
- Verify `.env.example` contains no real values and `.env`/config data is git-ignored.
- Run an end-to-end Streamlit flow with dummy/mock ticket data before live credentials.
- With the user's permission, run only one low-risk live Jira ticket and inspect for sensitive output/credential leakage.

## Verification and Acceptance Criteria

- Streamlit starts and presents two screens.
- Settings saves/loads configuration without echoing secrets.
- A request such as `create test cases for QA-102` extracts `QA-102`.
- Jira ticket data is fetched and normalized.
- The local template is loaded and merged.
- Ollama is used by default and `gemma3:1b` is not downloaded/pulled.
- Groq is used only under explicit selection or enabled Ollama-fallback.
- Generated test cases render in the chat pane as markdown.
- Missing Jira fields do not produce invented requirements.
- Credentials are absent from source, logs, generated plans, and git-tracked files.

## Risks and Decisions to Confirm

1. Where Settings will persist values: protected JSON or SQLite.
2. How acceptance criteria is stored in Jira (standard description text, a named custom field, or text embedded elsewhere).
3. Whether `.env` should be a bootstrap source only or remain the source of truth.
4. Which Groq model identifier and SDK/API style will be used.
5. Whether Ollama failures should always permit one automatic Groq fallback or require a user setting.
6. Whether the app should run from `src/app.py` or be relocated to the project root.

These items do not block preparation of the plan or initial module implementation; choices with external identifiers or credentials should be confirmed before those integrations are coded.

## Execution Boundary

No application code or live credential access is included in this planning step. Once the plan is approved, implementation should proceed one module at a time, with review checkpoints before the next module.
