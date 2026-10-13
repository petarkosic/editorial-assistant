# Editorial Assistant

A multi-agent editorial pipeline with a human-in-the-loop system: scout breaking
news, research it, and draft articles from it - approving or rejecting at each
stage, with an LLM-as-judge quality score alongside every approval.

## Why this project

I wanted to build something that uses LLMs the way a newsroom could actually
trust them: the AI does the legwork, and a person makes the call.

Only one part of the pipeline is a real agent. The scout and the writer each
make a single LLM call. The research step runs a loop where the model decides
what to search for, which pages to read, and when it knows enough to write up
its findings. I kept that difference visible instead of calling everything an
"agent".

Every stage also gets a quality score from a second LLM acting as a judge, so
weak output is easy to spot. Nothing is approved until a person clicks approve.
The pipeline suggests, and the editor decides.

## Status

| Stage                                                                | Status      |
| -------------------------------------------------------------------- | ----------- |
| Scout - monitor an RSS feed, score importance, judge quality         | **Working** |
| Research - agentic tool-calling loop (search + fetch), judge quality | **Working** |
| Synthesis - draft an article from a brief, judge quality             | **Working** |
| Offline evaluation suite                                             | Not built   |

## Architecture

```mermaid
flowchart LR
    subgraph Client["Browser"]
        UI["React + Vite UI<br/>TanStack Query polling"]
    end

    subgraph API["FastAPI"]
        Routers["runs and stories routers"]
    end

    subgraph Jobs["Background jobs (in-process asyncio)"]
        Scout["Scout<br/>one LLM call"]
        Research["Research agent<br/>search, fetch, finish loop"]
        Synthesis["Synthesis<br/>one LLM call"]
        Judge["Judge<br/>scores every stage"]
    end

    DB[("Postgres")]

    subgraph External["External services"]
        News["Google News RSS"]
        LLM["Gemini<br/>OpenAI-compatible API"]
        Tavily["Tavily search"]
        Web["News websites"]
        Langfuse["Langfuse tracing<br/>optional"]
    end

    UI -->|"REST /api"| Routers
    Routers <-->|"runs, stories, drafts"| DB

    Routers -->|"1. new run"| Scout
    Routers -->|"2. editor selects stories"| Research
    Routers -->|"3. editor approves brief"| Synthesis
    Routers -.->|"4. editor approves draft"| DB

    Scout --> Judge
    Research --> Judge
    Synthesis --> Judge

    Scout --> News
    Scout --> LLM
    Research --> LLM
    Research --> Tavily
    Research --> Web
    Synthesis --> LLM
    Judge --> LLM

    Jobs -->|"results, research trace, scores"| DB
    Jobs -.-> Langfuse
```

Work only moves forward when an editor approves it (steps 2 to 4). The UI polls
the API while a stage is running, and each stage ends with a judge score.

The backend is one Python package, `backend/app/`, organised by feature. Inside
each feature `agent.py` is pure (no database, no web), `service.py` runs the
background task, `repository.py` holds the queries and `router.py` the HTTP.

- `scout/` - monitors an RSS feed, scores each article's importance in one LLM
  call.
- `research/` - an agentic tool-calling loop; the model decides what to
  `search` for and which URLs to `fetch`, then writes the brief.
- `synthesis/` - drafts an article from a research brief in one LLM call.
- `judge/` - LLM-as-judge, one rubric per stage.
- `runs/`, `stories/` - the HTTP API and the run and story lifecycle.
- `jobs/` - background task runner and the startup sweep.
- `core/`, `db/` - settings, LLM client, statuses; models and migrations.
- `frontend/` - React + Vite.

## Running it locally

```bash
docker compose up -d db
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --port 8000
```

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Copy `.env.example` to `.env` and set a real `OPENAI_API_KEY` (Gemini, via
[AI Studio](https://aistudio.google.com/)) for the scout to actually run, and
a `TAVILY_API_KEY` ([tavily.com](https://tavily.com)) for the
research agent's `search` tool.

## Known limitations

- **No auth.** The API is unauthenticated and single-tenant - deferred for
  the MVP, deliberately.
- **No automated tests yet.** Implementation-first pass; tests are a planned
  follow-up.
- **No search-result caching or rate-limit handling** beyond what Tavily's
  free tier gives you - expect to hit its monthly cap with heavy use.
