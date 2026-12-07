# LangGraph + Streamlit AI Chatbot

A conversational AI chatbot built with **Streamlit**, **LangGraph**, and **Google Gemini**. It can search the web, perform calculations, stream responses in real time, and remember every conversation using a local SQLite database.

---

## Table of Contents

- [Features](#features)
- [How It Works](#how-it-works)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Environment Variables](#environment-variables)
  - [Running the App](#running-the-app)
- [Using the App](#using-the-app)
- [Configuration](#configuration)
- [Data & Persistence](#data--persistence)
- [Security Notes](#security-notes)
- [Publishing to GitHub](#publishing-to-github)
- [Troubleshooting](#troubleshooting)
- [Known Limitations & Ideas](#known-limitations--ideas)

---

## Features

- **Streaming replies** — responses appear token by token as Gemini generates them.
- **Agentic tool use** — the model decides on its own when to search the web or use a calculator.
- **Web search** — live results through DuckDuckGo (`DuckDuckGoSearchRun`).
- **Calculator tool** — add, subtract, multiply, and divide, with divide-by-zero protection.
- **Persistent conversations** — every chat is saved in `chatbot.db` via LangGraph's `SqliteSaver`, so history survives app restarts.
- **Multi-chat sidebar** — start a new chat or reopen any previous conversation by its auto-generated title (the first user message).
- **Clean secret handling** — the API key lives in `.env`, which is excluded from Git.

---

## How It Works

### Architecture

```text
┌──────────────────────────────┐
│   Streamlit UI (frontend.py) │
│   chat input · sidebar ·     │
│   streaming output           │
└──────────────┬───────────────┘
               │ HumanMessage + thread_id
               ▼
┌──────────────────────────────┐
│  LangGraph agent (backend.py)│
│                              │
│  START → chat_node ──┐       │
│            ▲         │       │
│            │    tool call?   │
│            │         ▼       │
│          tools ◄─────┘       │
│            │                 │
│            └── final ──► END │
└──────────────┬───────────────┘
               │ every checkpoint
               ▼
     SqliteSaver → chatbot.db
```

### Request lifecycle

1. The user types a message in the Streamlit chat input.
2. `frontend.py` wraps it in a `HumanMessage` and calls `chatbot.stream(...)` with the current `thread_id`.
3. The `chat_node` sends the full message history to Gemini (`gemini-3.5-flash-lite`).
4. If Gemini requests a tool, LangGraph routes to `ToolNode`, which runs the DuckDuckGo search or calculator and feeds the result back to the model.
5. The model produces a final answer, which is streamed into the UI.
6. LangGraph saves the updated state to `chatbot.db` under that `thread_id`.
7. The sidebar collects all existing thread IDs with `retrieve_all_threads()` and shows the first user message of each as its title.

### Conversation state

The graph state is defined as:

```python
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
```

`add_messages` appends new messages to the conversation instead of overwriting them, which gives the chatbot its memory. The SQLite checkpointer stores that state after every step, keyed by `thread_id`, so each chat is an independent, resumable conversation.

---

## Tech Stack

| Layer | Technology | Version tested |
|---|---|---|
| UI | [Streamlit](https://streamlit.io/) | 1.68.0 |
| Agent orchestration | [LangGraph](https://langchain-ai.github.io/langgraph/) | 1.2.25 |
| Persistence | `langgraph-checkpoint-sqlite` | 3.1.3 |
| LLM | Google Gemini via `langchain-google-genai` | 4.5.4 |
| Tools | `langchain-community`, `ddgs` | 0.4.2 / 9.16.1 |
| Core abstractions | `langchain-core` | 1.9.0 |
| Config | `python-dotenv` | 1.2.4 |
| Language | Python | 3.13.11 |

---

## Project Structure

```text
chatbot/
├── backend.py          # Gemini model, tools, LangGraph graph, SQLite checkpointer
├── frontend.py         # Streamlit UI, chat threads sidebar, streaming output
├── requirements.txt    # Pinned Python dependencies
├── .env                # Your real API key (ignored by Git — never commit this)
├── .env.example        # Safe template showing the required variable names
├── .gitignore          # Files and folders excluded from Git
├── README.md           # This file
├── myenv/              # Local virtual environment (ignored by Git)
├── chatbot.db          # SQLite conversation history (ignored by Git)
├── chatbot.db-shm      # SQLite WAL shared-memory file (ignored by Git)
├── chatbot.db-wal      # SQLite WAL journal file (ignored by Git)
└── __pycache__/        # Python bytecode cache (ignored by Git)
```

> A fresh clone starts with **no chat history**. The database is created automatically on first run.

---

## Getting Started

### Prerequisites

- **Python 3.10+** (this project was tested on Python 3.13.11)
- A **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/app/apikey)
- An internet connection (needed for the LLM and the DuckDuckGo search tool)

### Installation

1. Open a terminal in the project folder:

   ```bash
   cd "C:\Users\Akansha Srivastav\OneDrive\Desktop\chatbot"
   ```

2. Create a virtual environment:

   ```bash
   python -m venv myenv
   ```

3. Activate it.

   **Windows PowerShell:**

   ```powershell
   .\myenv\Scripts\Activate.ps1
   ```

   If PowerShell blocks script execution, allow it for the current terminal only:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   ```

   **Windows Command Prompt:**

   ```bat
   myenv\Scripts\activate.bat
   ```

   **macOS / Linux:**

   ```bash
   source myenv/bin/activate
   ```

4. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

   Or install them manually:

   ```bash
   pip install streamlit langgraph langgraph-checkpoint-sqlite langchain-core langchain-google-genai langchain-community ddgs python-dotenv
   ```

### Environment Variables

Create a `.env` file in the project root. A template is provided in `.env.example`:

```env
GEMINI_API_KEY=your_google_ai_studio_api_key_here
```

`langchain-google-genai` reads the key from either **`GEMINI_API_KEY`** or **`GOOGLE_API_KEY`**. The name must match exactly.

> **Important:** the current `.env` in this folder defines `GOOGLE_GEMINI_KEY`, which the library does **not** read. Rename it to `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) so the key comes from the file. The app may appear to work today because a `GEMINI_API_KEY` is also set as a Windows user environment variable.

### Running the App

With the virtual environment activated:

```bash
streamlit run frontend.py
```

Streamlit opens `http://localhost:8501` in your browser. If it does not, open that URL manually.

To stop the app, press `Ctrl + C` in the terminal.

---

## Using the App

- **Send a message** using the input box at the bottom of the page.
- **New Chat** in the sidebar starts a fresh conversation with a new thread ID.
- **My Conversation** lists every saved chat. Click any title to reload that conversation.
- **Tool activity** is shown in a collapsible status box while the assistant searches the web or calculates.
- **Titles** come from the first 30 characters of the first user message; chats without a user message show `New Chat`.

Try prompts such as:

- `What are the latest AI announcements this week?` (uses web search)
- `What is 128 * 47.5?` (uses the calculator)
- `Search for the weather in Mumbai and then tell me 25 + 17.` (uses both tools)

---

## Configuration

| Setting | Where | Default |
|---|---|---|
| Gemini model | `backend.py` → `ChatGoogleGenerativeAI(model=...)` | `gemini-3.5-flash-lite` |
| Registered tools | `backend.py` → `tools = [search_tool, calculator]` | DuckDuckGo search, calculator |
| Database location | `backend.py` → `sqlite3.connect(database="chatbot.db")` | `chatbot.db` in the project root |
| System prompt | Not configured | Gemini's default behavior |

To change the model, edit the model ID in `backend.py`:

```python
llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash")

# To read the key explicitly from .env instead of relying on the default
# environment variable lookup:
# import os
# llm = ChatGoogleGenerativeAI(
#     model="gemini-3.5-flash",
#     api_key=os.getenv("GEMINI_API_KEY"),
# )
```

To add a tool, decorate a Python function with `@tool`, give it a clear docstring (the LLM uses it to decide when to call the tool), and add it to the `tools` list.

---

## Data & Persistence

- Every conversation is stored in **`chatbot.db`** (plus `chatbot.db-wal` and `chatbot.db-shm` while the app is running).
- Chat threads are identified by a **UUID** generated in `frontend.py`.
- The sidebar reads all thread IDs from the checkpointer, so conversations remain available after restarting the app.
- **To reset all history:** stop the app, then delete `chatbot.db`, `chatbot.db-shm`, and `chatbot.db-wal`. A new database is created on the next run.
- The database contains your conversations and is **excluded from Git** by `.gitignore`.

---

## Security Notes

- **Never commit `.env`.** It contains your API key, which is tied to your Google account and billing.
- `.gitignore` already excludes `.env`, `.env.*`, and the SQLite database files. `.env.example` is intentionally allowed.
- If you ever commit a key by accident:
  1. Revoke/rotate the key immediately in [Google AI Studio](https://aistudio.google.com/app/apikey).
  2. Remove it from Git history (for example with `git rm --cached .env` plus a history-rewrite tool such as `git filter-repo`).
  3. Commit the fix and push again.
- This app has **no authentication**. Anyone who can access the running app can read all stored conversations. Keep it local, or add authentication before deploying it publicly.

---

## Publishing to GitHub

This folder is not a Git repository yet. To publish it:

```bash
git init
git add .
git status
```

Before committing, confirm that `.env` and `myenv/` are **not** listed in `git status`. You can verify the ignore rules directly:

```bash
git check-ignore -v .env
git check-ignore -v myenv
```

Both should print the matching `.gitignore` rule. Then commit and push:

```bash
git commit -m "Initial commit: LangGraph + Streamlit chatbot"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

If `.env` was committed before you added `.gitignore`, untrack it without deleting the local file:

```bash
git rm --cached .env
git commit -m "Stop tracking .env"
```

> `.env` is deliberately **not** pushed. Teammates should copy `.env.example` to `.env` and add their own key.

---

## Troubleshooting

| Problem | Likely cause / fix |
|---|---|
| `API key required for Gemini Developer API` | The key variable is missing or misnamed. Use `GEMINI_API_KEY` or `GOOGLE_API_KEY` in `.env`, then restart the app. |
| `ModuleNotFoundError: No module named ...` | The virtual environment is not active or dependencies are missing. Run `.\myenv\Scripts\Activate.ps1` then `pip install -r requirements.txt`. |
| `streamlit` is not recognized | Activate the virtual environment, or run `python -m streamlit run frontend.py`. |
| PowerShell refuses to activate the environment | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again. |
| Web search fails or returns errors | DuckDuckGo may be rate-limiting or the network may be blocked. Retry after a short wait. |
| `database is locked` | Another Streamlit process, script, or DB browser has the SQLite file open. Close it and restart. |
| Old conversations are missing | You are in a different folder, or `chatbot.db` was deleted. The database is local and is not cloned from Git. |
| Model not found / unsupported model | Update the model ID in `backend.py` to one available to your API key. |
| Assistant replies without using tools | Ask more explicitly (e.g., "search the web for...") or make the tool docstrings more descriptive. |
| Changes to `backend.py` are not reflected | Stop the app (`Ctrl + C`) and run `streamlit run frontend.py` again. |

---

## Known Limitations & Ideas

Current limitations:

- No user accounts or authentication — all threads share one local database.
- Chat titles are truncated first messages; there is no rename or delete button.
- Plain-text message rendering; assistant Markdown is displayed as text.
- No automated tests.
- No system prompt customization in the UI.

Possible next steps:

- Render responses with `st.markdown` and add syntax highlighting.
- Add rename/delete chat actions and a "clear all history" button.
- Add authentication and per-user thread isolation.
- Add document upload + RAG (retrieval-augmented generation).
- Make the model, tools, and system prompt configurable from the sidebar.
- Add tests and a Dockerfile for reproducible deployment.

---

Built with Streamlit, LangGraph, and Google Gemini.
