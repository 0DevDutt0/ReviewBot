<div align="center">

<img width="100%" src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=6,11,20&height=220&section=header&text=ReviewBot&fontSize=90&fontColor=fff&animation=twinkling&fontAlignY=38&desc=Autonomous%20AI%20Code%20Reviewer&descAlignY=58&descSize=22"/>

[![Typing SVG](https://readme-typing-svg.demolab.com?font=Fira+Code&size=20&duration=3000&pause=1000&color=58A6FF&center=true&vCenter=true&multiline=true&width=750&height=90&lines=Groq+%2B+Mistral+%2B+Ollama+%E2%80%94+three+LLMs+in+one+pipeline;Detects+10+AST+anti-patterns+%7C+LangGraph+StateGraph;140+tests+%C2%B7+81%25+coverage+%C2%B7+ruff+clean)](https://github.com/0DevDutt0/ReviewBot)

<br/>

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-FF6B6B?style=for-the-badge&logo=langchain&logoColor=white)](https://github.com/langchain-ai/langgraph)
[![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io)

[![Tests](https://img.shields.io/badge/Tests-140%20passed-brightgreen?style=for-the-badge&logo=pytest&logoColor=white)](tests/)
[![Coverage](https://img.shields.io/badge/Coverage-81%25-4CAF50?style=for-the-badge&logo=codecov&logoColor=white)](tests/)
[![Ruff](https://img.shields.io/badge/Ruff-clean-D7FF64?style=for-the-badge&logo=ruff&logoColor=black)](https://docs.astral.sh/ruff)
[![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](LICENSE)

<br/>

**Built by [Devdutt S](https://github.com/0DevDutt0)** — Kochi, Kerala, India &nbsp;·&nbsp; [devduttshoji123@gmail.com](mailto:devduttshoji123@gmail.com) &nbsp;·&nbsp; [LinkedIn](https://www.linkedin.com/in/devdutts/)

</div>

---

## What is ReviewBot?

> A production-grade **autonomous AI code reviewer** that wires three live LLM providers through a **LangGraph pipeline** to review any Python codebase end-to-end — detecting architectural issues, code quality anti-patterns, performance bottlenecks, and testing gaps, then enriching every finding with **educational explanations** written for the developer who will fix it.

---

## Architecture

```mermaid
flowchart TD
    classDef input    fill:#1f6feb,stroke:#388bfd,color:#fff
    classDef index    fill:#388bfd,stroke:#58a6ff,color:#fff
    classDef pipeline fill:#0d1117,stroke:#30363d,color:#c9d1d9
    classDef groq     fill:#f78166,stroke:#ff7b72,color:#fff
    classDef mistral  fill:#d2a8ff,stroke:#bc8cff,color:#000
    classDef ollama   fill:#56d364,stroke:#3fb950,color:#000
    classDef output   fill:#1f6feb,stroke:#388bfd,color:#fff

    CLI[CLI / REST API / GitHub Webhook]:::input
    CLI --> IDX

    subgraph IDX[" Codebase Indexer "]
        direction LR
        AST["AST Analyzer\n10 anti-patterns"]:::index
        DEP["Dependency Graph\nNetworkX + PageRank"]:::index
        RAD["Radon\nCC + MI scores"]:::index
    end

    IDX --> STATE["ReviewState\nTypedDict"]:::pipeline

    STATE --> PL

    subgraph PL[" LangGraph StateGraph — Parallel Pipeline "]
        direction TB
        CTX["context_loader"]:::pipeline
        ARC["Architect Agent\nGroq · llama-3.3-70b"]:::groq
        QUA["Quality Agent\nMistral · Codestral"]:::mistral
        PER["Performance Agent\nOllama · qwen3-coder:30b"]:::ollama
        TST["Test Agent\nGroq · llama-3.3-70b"]:::groq
        CON["Consensus Builder\ndedup + merge"]:::pipeline
        EDU["Educator Agent\nMistral · Codestral"]:::mistral
        REP["Report Generator"]:::pipeline

        CTX --> ARC
        ARC -- "parallel\nasyncio.gather" --> QUA & PER & TST
        QUA & PER & TST --> CON
        CON --> EDU
        EDU --> REP
    end

    REP --> MD["Markdown Report"]:::output
    REP --> DB["SQLite\nSQLAlchemy async"]:::output
    REP --> GH["GitHub Reviews API"]:::output
```

---

## LLM Providers at a Glance

<div align="center">

| | Groq | Mistral | Ollama |
|:---:|:---:|:---:|:---:|
| **Model** | `llama-3.3-70b-versatile` | `codestral-latest` | `qwen3-coder:30b` |
| **Used for** | Architecture + Tests | Quality + Educator | Performance |
| **SDK** | `AsyncOpenAI` (OpenAI-compat) | `mistralai` official | `httpx.AsyncClient` |
| **Timeout** | 30 s | 30 s | 120 s |
| **Retry** | Tenacity · 3× · exp backoff | Tenacity · 3× · exp backoff | Tenacity · 3× · exp backoff |
| **Runs locally?** | No | No | **Yes** |

</div>

---

## What Gets Detected

<div align="center">

```
╔══════════════════════════════════════════════════════════════════════╗
║              AST ANTI-PATTERN DETECTION ENGINE                       ║
╠══════════════════════════════════════════════════════════════════════╣
║  [HIGH]   Mutable default argument        def f(items=[]):          ║
║  [HIGH]   Bare except clause              except:  pass             ║
║  [HIGH]   Missing error handling          open(f) outside try       ║
║  [HIGH]   God function                    >50 lines OR CC > 10      ║
║  [HIGH]   Tight coupling                  >3 concrete deps __init__ ║
║  [MED]    Star import                     from os import *          ║
║  [MED]    Long parameter list             def f(a,b,c,d,e,f):       ║
║  [MED]    Global variable mutation        global x  inside fn       ║
║  [LOW]    Dead code after return/raise    unreachable statements     ║
║  [LOW]    Feature envy                    >3 accesses on same obj    ║
╚══════════════════════════════════════════════════════════════════════╝
```

</div>

Plus **LLM-powered detection** of architectural smells, N+1 query patterns, missing test coverage, and performance bottlenecks — things static analysis misses.

---

## Pipeline Flow (Animated)

```
START
  │
  ▼
┌─────────────────────────────┐
│       context_loader        │  ← reads codebase index + PR diff
└────────────┬────────────────┘
             │
             ▼
┌─────────────────────────────┐
│  architect_agent  [Groq]    │  ← circular deps, coupling, SOLID
└────────────┬────────────────┘
             │
      ┌──────┴──────┐  asyncio.gather (parallel)
      ▼      ▼      ▼
  ┌───────┐ ┌─────────┐ ┌────────┐
  │Quality│ │Perf     │ │Test    │
  │Mistral│ │Ollama   │ │Groq    │
  └───┬───┘ └────┬────┘ └───┬────┘
      └──────────┴───────────┘
                 │
                 ▼
  ┌──────────────────────────────┐
  │  consensus_builder           │  ← dedup by (file, line overlap, title)
  └──────────────┬───────────────┘
                 │
                 ▼
  ┌──────────────────────────────┐
  │  educator_agent  [Mistral]   │  ← why_it_matters, mental_model,
  │                              │    step_by_step_fix, learn_more_url
  └──────────────┬───────────────┘
                 │
                 ▼
  ┌──────────────────────────────┐
  │  report_generator            │  ← Markdown + DB save + GitHub post
  └──────────────────────────────┘
```

---

## Quick Start

```bash
# 1. Clone and install
git clone https://github.com/0DevDutt0/ReviewBot.git
cd ReviewBot
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -e ".[dev]"

# 2. Configure
cp .env.example .env
# Fill in GROQ_API_KEY, MISTRAL_API_KEY (Ollama is local — no key needed)

# 3. Review a codebase
reviewbot index ./my-project
reviewbot review ./my-project --output report.md

# 4. See stats
reviewbot stats ./my-project

# 5. Start the REST API
uvicorn reviewbot.api.main:app --reload

# 6. Open the Streamlit dashboard
streamlit run dashboard/app.py
```

---

## Configuration

All secrets load from `.env` via Pydantic Settings — **nothing hardcoded**.

| Variable | Description | Default |
|---|---|---|
| `GROQ_API_KEY` | Groq API key | — |
| `GROQ_MODEL` | Groq model ID | `llama-3.3-70b-versatile` |
| `MISTRAL_API_KEY` | Mistral API key | — |
| `MISTRAL_MODEL` | Mistral model ID | `codestral-latest` |
| `OLLAMA_BASE_URL` | Ollama server URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | Local model name | `qwen3-coder:30b` |
| `GITHUB_TOKEN` | PAT for posting reviews | — |
| `GITHUB_WEBHOOK_SECRET` | HMAC webhook secret | — |
| `DATABASE_URL` | Async DB URL | `sqlite+aiosqlite:///./reviewbot.db` |

---

## API Endpoints

| Method | Endpoint | Description |
|:---:|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/reviews` | Trigger a new AI review |
| `GET` | `/api/v1/reviews/{id}` | Fetch review by ID |
| `GET` | `/api/v1/reviews` | List reviews (paginated) |
| `POST` | `/api/v1/codebase/index` | Index a codebase |
| `GET` | `/api/v1/codebase/stats` | DB statistics |
| `POST` | `/webhook/github` | GitHub PR webhook (HMAC-verified) |

---

## Recommendation Logic

```
Any CRITICAL finding          →   REQUEST_CHANGES
≥ 3 HIGH findings             →   REQUEST_CHANGES
All MEDIUM / LOW / INFO       →   COMMENT
Zero findings                 →   APPROVE
```

---

## GitHub Webhook

Point your repo's webhook at `POST /webhook/github`.  
Every request is verified with **HMAC-SHA256** (`X-Hub-Signature-256`, constant-time `hmac.compare_digest`).

Triggers on: `pull_request` → `opened` · `synchronize` · `reopened`

---

## Tech Stack Decisions

<details>
<summary><b>Why these specific choices? (click to expand)</b></summary>

| Choice | Reason |
|---|---|
| **LangGraph `Send` API** | Runs quality / performance / test agents in true parallel via `asyncio.gather` — not sequential |
| **`AsyncOpenAI` for Groq** | Groq is OpenAI-compatible; no custom HTTP wrapper needed |
| **`mistralai` SDK** | Official async client with `chat.complete_async()` |
| **`httpx` for Ollama** | Raw async HTTP — no SDK dependency for local models |
| **Tenacity exponential backoff** | 3 attempts, 2–30 s window — handles 429 / 503 without hammering |
| **`@asynccontextmanager lifespan`** | FastAPI's `@app.on_event` is deprecated since 0.93 |
| **`hmac.compare_digest`** | Constant-time comparison prevents timing attacks on webhook secret |
| **`StrEnum` (Python 3.11+)** | No `str, Enum` mixin boilerplate; direct string comparisons work |
| **Pydantic Settings** | All secrets validated at startup — fail-fast, never hardcoded |
| **aiosqlite + SQLAlchemy async** | Real async ORM, not blocking DB calls in an async server |

</details>

---

## Test Suite

```
tests/
├── test_ast_analyzer.py        # all 10 anti-patterns
├── test_dependency_graph.py    # NetworkX + PageRank + cycle detection
├── test_consensus.py           # dedup logic + recommendation matrix
├── test_report_generator.py    # Markdown output structure
├── test_groq_client.py         # retry on 429, JSON parsing
├── test_mistral_client.py      # SDK mock + retry
├── test_ollama_client.py       # httpx mock + 120s timeout
├── test_pipeline.py            # end-to-end LangGraph flow (mocked LLMs)
├── test_api.py                 # FastAPI routes + HMAC webhook
├── test_cli.py                 # Typer CLI runner
└── test_agents.py              # all 5 agents, parse_severity, _safe_float
```

```bash
pytest                          # run all 140 tests
pytest --cov=reviewbot          # with coverage report
ruff check .                    # lint (zero errors)
```

---

<div align="center">

<img width="100%" src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=6,11,20&height=120&section=footer"/>

**[Devdutt S](https://github.com/0DevDutt0)** — Junior AI/ML Engineer · Kochi, Kerala, India

[devduttshoji123@gmail.com](mailto:devduttshoji123@gmail.com) &nbsp;·&nbsp; [GitHub](https://github.com/0DevDutt0) &nbsp;·&nbsp; [LinkedIn](https://www.linkedin.com/in/devdutts/)

</div>
