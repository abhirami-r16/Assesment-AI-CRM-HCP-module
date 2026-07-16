# AI-First CRM HCP Module – Log Interaction Screen

This project is a premium full-stack conceptualization of an AI-First CRM Healthcare Professional (HCP) module. It implements a split-screen layout designed for medical sales representatives:
- **Left Panel (Interaction Details)**: A structured workspace form built to match the visual layout and fields of the assignment screenshot, complete with input locks, custom lists, radio sentiments, and AI-highlight animations.
- **Right Panel (AI Assistant)**: A conversational chat interface that enables reps to populate, modify, and submit the structured form entirely through natural language instructions, driven by a **LangGraph** backend state graph and **Groq** LLM.

---

## Technical Stack & Architecture

- **Frontend**: React UI with **Redux** for state management, custom SVG icons, dark/light theme options, and Google **Inter** typography.
- **Backend**: Python with **FastAPI** serving both API routes and static frontend production files.
- **AI Agent Framework**: **LangGraph** orchestrating classifier, executor, and responder nodes.
- **LLM**: **Groq API** (`gemma2-9b-it` model) with a robust, custom rule-based extraction fallback for offline / local-only testing.
- **Database**: Relational SQL database support with **SQLAlchemy**. Out-of-the-box it uses SQLite for zero-setup execution, but it includes `pymysql` and `psycopg2-binary` drivers, making it fully ready for **MySQL** and **PostgreSQL** integrations via setting the `DATABASE_URL` environment variable.

---

## LangGraph AI Agent & 7 Active Tools

The LangGraph state machine controls the CRM form flow. It parses natural instructions, updates form fields, maintains transaction state, and saves records. It implements **seven (7) tools** for CRM activities:

1. **`log_interaction` (Mandatory)**: Captures natural meeting narratives (e.g., *"Met dr.abhirami, yesterday discussed about product x efficiency, negative sentiment, shared brochure"*). It extracts the HCP name, date, sentiment, time, topics, and materials, and automatically populates the form on the left.
2. **`edit_interaction` (Mandatory)**: Updates specific form fields selectively based on corrective prompts (e.g., *"Actually, the sentiment was positive and change the name to Dr. John"*), keeping other fields unchanged.
3. **`schedule_follow_up`**: Resolves conversational relative dates (like *"next Friday"* or *"in 2 weeks"*) relative to the current date and writes it directly to the follow-up date picker.
4. **`clear_form`**: Empties the workspace form state to start fresh.
5. **`submit_form`**: Validates the workspace data, writes the interaction to the SQL database (serializing lists like Materials and Samples to JSON strings), resets the workspace, and logs the entry in the registry.
6. **`generate_summary`**: Generates a professional, concise summary based on topics and outcomes to save as a CRM memo.
7. **`suggest_next_step`**: Serves as a coaching agent, recommending action steps based on sentiment (e.g. Objections handling for negative sentiment, clinical trials emails for positive sentiment).

---

## Project Structure

```
c:/Assesment/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── agent.py         # LangGraph state machine & tool definitions
│   │   ├── database.py      # SQLAlchemy model schemas & session manager
│   │   └── main.py          # FastAPI application server & static build serving
│   ├── tests/
│   │   └── test_agent.py    # Automated test cases for the 7 tools
│   ├── requirements.txt     # Python backend dependencies
│   └── hcp_crm.db           # SQLite database file (created on startup)
└── frontend/
    ├── dist/                # Compiled React assets (served by FastAPI)
    ├── src/
    │   ├── App.jsx          # Redesigned screenshot-matching UI
    │   ├── main.jsx         # Redux store configuration & entrypoint
    │   └── styles.css       # Layout styles (matching screenshot) & Inter font
    ├── index.html           # Frontend entrypoint
    └── package.json         # Node dev dependencies
```

---

## Installation & Running

### Step 1: Install Dependencies

Make sure you have python and node installed.

**Backend Setup:**
```bash
cd backend
python -m pip install -r requirements.txt
```

**Frontend Setup:**
```bash
cd frontend
npm install
```

### Step 2: Configure Environment (Optional)

Create a `.env` file in the `backend/` directory:

```env
# Optional: Set your Groq API Key (falls back to robust rule-based parsing if empty)
GROQ_API_KEY=gsk_your_groq_api_token
GROQ_MODEL=gemma2-9b-it

# Optional: Configure database connection dialect (defaults to SQLite)
# DATABASE_URL=postgresql://user:pass@host:port/dbname
# DATABASE_URL=mysql+pymysql://user:pass@host:port/dbname
```

### Step 3: Run the Application

Start the FastAPI server (it serves the built React app statically on `/`):

```bash
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open your browser and navigate to:
**[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**

*Note: If you modify the React frontend code, compile it using `npm run build` in the `frontend/` directory to update the static assets served by uvicorn.*

---

## Verification & Automated Tests

To run the automated test suite verifying tool extraction, relative dates, and database serialization:

```bash
python backend/tests/test_agent.py
```
All seven tools are tested with strict assertions, exiting with `exit code 0`.
