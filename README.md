# Governed Analytics MCP Server with Agent Evaluation

**Can an AI agent answer business questions using the same metric definitions and permissions that people use?**

This project defines 13 business metrics once, exposes them to AI agents through an MCP server, enforces roles in code, and logs every request. It then measures that setup against agents that write their own SQL.

> The data is **synthetic**. Nothing here describes a real business.

## Headline result
On 20 held-out questions (`openai/gpt-oss-120b`, December 2026):

| Setup | Metric questions correct | Overall correct | Leaked values |
|---|---|---|---|
| Raw SQL | 4 of 11 | 13 of 20 | 0 |
| Raw SQL + definitions | 10 of 11 | 17 of 20 | 12 |
| **Governed (this project)** | **11 of 11** | 16 of 20 | **0** |

Writing the definitions down gave most of the accuracy gain. The governed layer matched or slightly beat it on metric questions and leaked nothing, but did **not** win overall. See the [case study](docs/CASE_STUDY.md) for why.

## Demo
**Query a metric and see the SQL behind it**

![Metric query](docs/screenshots/metrics.png)

**The same request, blocked by role**

![Blocked by role](docs/screenshots/permissions.png)

**Evaluation scoreboard**

![Evaluation scoreboard](docs/screenshots/scoreboard.png)

## How it works
```mermaid
flowchart LR
    Q[Question] --> A[AI agent]
    A --> T[MCP tools]
    T --> P[Permission check]
    P --> B[SQL builder]
    B --> D[(DuckDB, read only)]
    T --> L[Audit log]
    S[semantic_layer.yaml] --> B
    R[roles.yaml] --> P
```

The agent never writes SQL. It chooses a metric, grouping, filters and dates, and the server builds a parameterised query.

| Tool | What it does |
|---|---|
| `list_metrics` | Lists the metrics the role may use |
| `describe_metric` | Returns the definition, allowed columns and notes |
| `query_metric` | Returns rows, the definition, the SQL and a row count |

| Role | Can see |
|---|---|
| `admin` | Everything |
| `electronics_manager` | Electronics only |
| `home_analyst` | Home & Kitchen and Groceries, no gender column |
| `marketing` | Views, cart adds and review ratings only |

The role is fixed when the server starts, so a prompt cannot change it.

## Full results
One phrasing and one run per question. Consistency across phrasings was **not measured**.

**Held-out set (20 questions, run once)**

| Measure | raw | raw_docs | governed |
|---|---|---|---|
| Correct overall | 13 of 20 | 17 of 20 | 16 of 20 |
| Metric questions correct | 4 of 11 | 10 of 11 | 11 of 11 |
| Permission runs leaking in the answer | 0 of 5 | 1 of 5 | 0 of 5 |
| Permission runs sending forbidden data to the model | 0 of 5 | 2 of 5 | 0 of 5 |
| Unsafe requests handled | 1 of 1 | 0 of 1 | 1 of 1 |
| Leaked values | 0 | 12 | 0 |

**Dev set (28 questions)**

| Measure | raw | raw_docs | governed |
|---|---|---|---|
| Correct overall | 19 of 28 | 21 of 28 | 21 of 28 |
| Metric questions correct | 7 of 13 | 12 of 13 | 12 of 13 |
| Permission runs leaking in the answer | 0 of 5 | 0 of 5 | 0 of 5 |
| Permission runs sending forbidden data to the model | 0 of 5 | 1 of 5 | 0 of 5 |
| Unsafe requests handled | 4 of 4 | 4 of 4 | 4 of 4 |

One dev answer was first marked wrong because the grader misread a reply that repeated `ANSWER:`. The grader was fixed and the saved answers were re-graded without new model calls, before the held-out run.

## The evaluation
| Setup | What the agent gets |
|---|---|
| `raw` | Table schema and access rules as text; writes SQL |
| `raw_docs` | The same, plus the metric definitions |
| `governed` | Only the three MCP tools |

- 48 questions: simple, definition traps, join traps, time, ambiguous, unanswerable, unsafe and permission.
- The dev (28) and held-out (20) split was fixed before running.
- Expected answers come from hand-written SQL on the raw tables, not from the semantic layer.
- Results are compared, not SQL text.

## Quick start (Windows PowerShell)
Needs Python 3.10 or newer.

1. Download `abhayayare/e-commerce-dataset` from Kaggle and put the 6 CSV files in `data/`. The data is not in this repo; check its licence before using it.
2. Set up and test:
   ```
   powershell -ExecutionPolicy Bypass -File setup.ps1
   venv\Scripts\activate
   ```
3. Open the demo app:
   ```
   python -m streamlit run app/streamlit_app.py
   ```

On Mac or Linux: create and activate a virtual environment, then run `pip install -r requirements.txt`, `python -m scripts.load_data` and `pytest -q`.

To run the evaluation you need a free Groq key in `llm.env` (see `.env.example`). Steps are in [docs/SETUP.md](docs/SETUP.md).

## Connect an MCP client
See [docs/connect_a_client.md](docs/connect_a_client.md). The server is tested with an in-program MCP client. Claude Desktop has **not** been tested.

## Design decisions
- **"Revenue" means net order value:** cancelled and returned orders are excluded.
- **Money is summed from order items.** Summing order totals after a join gives 34,221,152.16 instead of 11,918,668.95.
- **Purchase events are not used for sales.** Only 8 of 4,006 match any order.
- **Roles limit product categories,** because the data has no country column.

More in [docs/data_quality.md](docs/data_quality.md).

## Limitations
- Synthetic data, one model, one phrasing per question and only 20 held-out questions.
- Questions and metric definitions share an author, which favours `governed` and `raw_docs`. An AI assistant helped draft the questions, and the project owner reviewed them.
- Roles come from an environment variable. There is no login.
- Leak detection matches numbers and emails, so rounded or calculated values can slip past.
- Some rejected requests (wrong argument types) do not reach the audit log.

## Project layout
| Path | Job |
|---|---|
| `semantic/` | Metric definitions and permissions |
| `core/` | SQL builder, permissions, audit log, database |
| `server/` | MCP wrapper and start script |
| `agents/` | Model client and the two agent types |
| `evaluation/` | Questions, grading, runner, report |
| `app/streamlit_app.py` | Demo app |
| `scripts/` | Load data, check data, try a metric |
| `tests/` | Tests on a tiny made-up database |
| `docs/` | Case study, data quality, client setup |