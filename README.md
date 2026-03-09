# FinSolve — Internal AI Chatbot

 A role-aware RAG-powered internal chatbot , built with FastAPI, ChromaDB, Groq LLaMA, and Streamlit.

##  What is this?

FinSolve is an intelligent internal assistant that lets employees query company knowledge based on their role and department access. It uses **Retrieval-Augmented Generation (RAG)** to fetch relevant information from a vector database and generate grounded responses via **Groq's LLaMA model**.

##  Features

- 🔐 **JWT Authentication** — Secure login with token-based sessions
- 🏢 **Role-Based Access Control (RBAC)** — Department-level data isolation
- 🤖 **RAG Pipeline** — ChromaDB vector search + Groq LLaMA generation
- 💬 **Multi-turn Conversations** — Context-aware chat history per session
- 📊 **5 Department Knowledge Bases** — Finance, HR, Marketing, Engineering, General
- 🎨 **Polished Streamlit UI** — Clean, responsive chat interface

##  Project Structure

```
finsolve/
├── backend/
│   ├── main.py                  # FastAPI entry point
│   ├── middleware/
│   │   └── rbac.py              # JWT auth + role enforcement
│   ├── routes/
│   │   ├── auth.py              # Login, profile endpoints
│   │   └── chat.py              # RAG chat endpoints
│   └── services/
│       ├── embeddings.py        # ChromaDB retrieval
│       ├── llm.py               # Groq LLaMA integration
│       └── rag.py               # RAG orchestration pipeline
├── config/
│   ├── roles.py                 # Role definitions & demo users
│   └── settings.py              # Environment config (pydantic)
├── data/
│   ├── finance/                 # Financial reports, budgets
│   ├── hr/                      # HR policies, employee data
│   ├── marketing/               # Campaign data, metrics
│   ├── engineering/             # Sprint data, architecture docs
│   └── general/                 # Company policies, FAQs
├── frontend/
│   └── app.py                   # Streamlit chat interface
├── tests/
│   ├── test_rag.py
│   └── test_rbac.py
├── ingest.py                    # Data ingestion pipeline
├── requirements.txt
└── .env.example
```

---

##  Roles & Access

| Role | Accessible Departments |
|------|----------------------|
| 👑 C-Level Executive | Finance, HR, Marketing, Engineering, General |
| 💰 Finance Team | Finance, General |
| 👥 HR Team | HR, General |
| 📣 Marketing Team | Marketing, General |
| ⚙️ Engineering | Engineering, General |
| 🧑‍💼 Employee | General only |

---

##  Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | FastAPI, Python |
| **LLM** | Groq API (LLaMA 3.3 70B) |
| **Vector DB** | ChromaDB |
| **Embeddings** | all-MiniLM-L6-v2 |
| **Auth** | JWT (PyJWT) |
| **Frontend** | Streamlit |
| **Config** | Pydantic Settings |

---

##  Getting Started

### 1. Clone the repo
```bash
git clone https://github.com/ManiBonagiri/finsolve.git
cd finsolve
```

### 2. Create virtual environment
```bash
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # Mac/Linux
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set up environment variables
```bash
cp .env.example .env
```
Edit `.env` and add your Groq API key:
```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```
Get a free key at [console.groq.com](https://console.groq.com)

### 5. Run data ingestion
```bash
python ingest.py
```

### 6. Start the backend
```bash
uvicorn backend.main:app --reload --port 8000
```

### 7. Start the frontend
```bash
streamlit run frontend/app.py
```

Open **http://localhost:8501** in your browser.

---

##  Demo Accounts

| Email | Password | Role |
|-------|----------|------|
| peter.pandey@finsolve.com | clevel123 | C-Level Executive |
| alice@finsolve.com | finance123 | Finance Team |
| bob@finsolve.com | hr123 | HR Team |
| carol@finsolve.com | marketing123 | Marketing Team |
| dave@finsolve.com | eng123 | Engineering |
| eve@finsolve.com | emp123 | Employee |

---

##  API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/login` | Login and get JWT token |
| `GET` | `/api/auth/me` | Get current user profile |
| `POST` | `/api/chat/query` | Send a message to Tony (RAG) |
| `GET` | `/api/chat/history` | Get chat history |
| `DELETE` | `/api/chat/history` | Clear chat history |
| `GET` | `/api/chat/health` | Health check |

Swagger docs available at: **http://localhost:8000/docs**

---

##  How the RAG Pipeline Works

```
User Query
    │
    ▼
Role Check (RBAC)
    │
    ▼
Dept Intent Detection
    │
    ▼
ChromaDB Vector Search
    │
    ▼
Context Building
    │
    ▼
Groq LLaMA Generation
    │
    ▼
Grounded Response
```



##  License

This project is for educational and demonstration purposes.

