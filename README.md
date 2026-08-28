# SalesPilot AI

**AI-powered Sales Intelligence & Lead Analysis**

A portfolio project that automates the first pass of B2B lead triage: understand a lead, score it, extract structured requirements, recommend suppliers, and answer sales questions through a chat assistant — all backed by a real database, not hardcoded demo responses.

---

## Problem Statement

A B2B marketplace or sales team receives leads as free-form text: a company name, a vague requirement, sometimes a budget. Manually reading, scoring, and researching suppliers for each one doesn't scale. SalesPilot AI automates that first pass — extracting structured data from messy text, producing an explainable priority score, and matching real suppliers — while keeping a human in the loop for the final call.

---

## Features

- **Lead management** — create, list, filter, and search leads
- **AI lead analysis** — structured score (0–10), priority, extracted requirements, reasoning, and recommended action
- **LangGraph workflow** — a small multi-step agent graph that analyzes a lead and conditionally searches for suppliers
- **Supplier recommendation** — detects the correct product category from free text, queries real suppliers, and explains the pick using only real data
- **Tool-calling AI assistant** — a chat interface that answers questions about leads, suppliers, and statistics by calling real backend functions, never guessing
- **RAG-based policy Q&A** — answers sales-guideline questions (response times, escalation rules) grounded in real documents
- **Analytics dashboard** — KPIs, priority distribution, and industry/location/deal-value breakdowns

---

## Architecture

```mermaid
flowchart LR
    subgraph Client
        UI[React SPA]
    end

    subgraph Backend[FastAPI Backend]
        API[REST API]
        AI[AI Layer<br/>llm.py / tools.py / graph.py / rag.py]
    end

    subgraph Data
        PG[(PostgreSQL)]
        DOCS[(Guideline .txt files)]
        FAISS[(FAISS vector index<br/>in-memory)]
    end

    LLM[NVIDIA NIM<br/>Nemotron model]

    UI -->|/api/*| API
    API --> PG
    API --> AI
    AI --> LLM
    AI --> PG
    DOCS --> FAISS
    AI --> FAISS
```

The frontend never talks to the LLM directly — every AI feature goes through the FastAPI backend, which is the only place holding the API key and deciding when a call is safe to make.

---

## AI Architecture

```
LLM  →  Tools  →  Agent  →  LangGraph  →  RAG
```

- **LLM**: [NVIDIA NIM](https://build.nvidia.com)'s hosted, OpenAI-compatible API, model `nvidia/nemotron-3-super-120b-a12b`. Used through the standard `openai` Python SDK by simply pointing `base_url` at NVIDIA instead of OpenAI.
- **Tools** (`app/ai/tools.py`): plain Python functions — `search_leads`, `search_suppliers`, `search_products`, `get_lead_details`, `calculate_deal_value`, `get_business_statistics`, `detect_product_category`, `search_sales_guidelines`. Each does a real database query or a real calculation; the LLM never invents supplier names or does arithmetic itself.
- **Agent**: what makes the AI Assistant an *agent* rather than a chatbot is that it decides, per question, whether and which tool to call — the tool-calling loop in `app/ai/llm.py::chat_with_tools()` sends the tool list to the model, executes whatever it asks for, feeds the real result back, and repeats until it has a final answer.
- **LangGraph** (`app/ai/graph.py`): a small graph — `analyze lead → decide if suppliers are worth searching → search or skip → summarize` — used for the "run the full workflow on one lead" feature, distinct from the plain `/analyze` endpoint.
- **RAG** (`app/ai/rag.py`): sales-guideline `.txt` documents are chunked, embedded (`nvidia/nemotron-3-embed-1b`), and stored in a FAISS index built once and cached in memory. A question is embedded the same way, the closest chunks are retrieved, and only those real excerpts are handed to the LLM to answer from — if the excerpts don't cover the question, the model is instructed to say so rather than guess.

Where AI is deliberately **not** used: priority labels are computed from the score by fixed thresholds in plain Python (`app/services/lead_scoring.py`), and all analytics aggregates (`app/api/analytics.py`) are plain SQL — arithmetic and classification-by-threshold don't need an LLM.

---

## Database Schema

| Table | Purpose |
|---|---|
| `leads` | One row per incoming business enquiry. Indexed on `industry`, `location`, `status`, `priority` — the exact columns the Leads page filters by. |
| `lead_analysis` | The AI's structured output for a lead (score, reasoning, requirements, positive/negative factors). One-to-one with `leads` via a unique FK; re-analyzing overwrites it. |
| `suppliers` | Demo supplier directory — rating, MOQ, delivery time, bulk discount. |
| `products` | Demo product catalog, foreign-keyed to `suppliers`. |
| `users` | Minimal user record (no real auth implemented — out of scope for this project). |
| `documents` | Metadata for the RAG source files (the files themselves live in `data/documents/`). |

`suppliers.industry` stores a **product category** (e.g. "Office Furniture"), while `leads.industry` stores the buyer's **business sector** (e.g. "Construction") — these are different things and don't textually match. The supplier recommendation feature exists specifically to bridge that gap by classifying a lead's free-text requirement into the correct product category before searching.

---

## Tech Stack

**Frontend:** React, Tailwind CSS, React Router, Axios, Recharts, Lucide icons
**Backend:** FastAPI, Pydantic, SQLAlchemy
**Database:** PostgreSQL
**AI:** NVIDIA NIM (OpenAI-compatible), LangChain, LangGraph, FAISS
**Infra:** Docker, Docker Compose

---

## Setup

### Prerequisites
- Python 3.12+
- Node.js 20+
- Docker (for Postgres, or the full stack)
- A free NVIDIA API key from [build.nvidia.com](https://build.nvidia.com) (starts with `nvapi-`)

### Environment Variables

Copy `.env.example` to `.env` at the project root (used by Docker Compose) **and** to `backend/.env` (used when running the backend directly):

```bash
cp .env.example .env
cp .env.example backend/.env
```

Then edit both to add your `NVIDIA_API_KEY`. See `.env.example` for what each variable does.

---

## Running Locally (without Docker)

```bash
# 1. Start just Postgres
docker compose up postgres

# 2. Backend
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS/Linux
pip install -r requirements.txt
python -m app.services.seed     # seeds 20 suppliers, 55 products, 55 leads
uvicorn app.main:app --reload --port 8000

# 3. Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173 · Backend docs: http://localhost:8000/docs

## Running with Docker

```bash
docker compose up --build
```

This starts Postgres, the FastAPI backend, and the React frontend (served by nginx, which proxies `/api/*` to the backend). Same URLs as above. The seed script is **not** run automatically inside the container — run it once against the containerized Postgres if you want demo data:

```bash
docker compose exec backend python -m app.services.seed
```

## Running Tests

```bash
cd backend
pytest tests/ -v
```

Tests run against a separate `salespilot_test` database (created automatically) so they never touch your seeded demo data.

---

## Example Queries

Try these in the AI Assistant page:

- "Show me high-value leads from Mumbai."
- "Find suppliers for the highest-priority lead."
- "Summarize today's important leads."
- "What should I do with a high-priority lead?" *(answered from the guideline documents via RAG)*
- "Which industry has the highest potential deal value?"

Or from the Leads page: create a lead, click **Analyze Lead**, then open its detail page and click **Find Suppliers**.

---

## Future Improvements

- Real authentication (JWT-based login) instead of the placeholder `users` table
- Streaming responses for the AI Assistant instead of waiting for the full reply
- Persisting the FAISS index to disk instead of rebuilding it in memory on first use
- Pagination/caching for the supplier and product catalogs as they grow
- A second LLM provider as a fallback if NVIDIA NIM is unavailable
