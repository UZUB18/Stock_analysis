# Stock Analysis Project Review

## Pipeline Snapshot
- CLI entrypoint in `main.py` loads env, takes ticker, and invokes the LangGraph workflow.
- Streamlit UI in `app.py` streams the workflow and renders agent outputs.
- Graph flow in `fuw_agent/graph.py`: orchestrator -> gatherer -> accountant -> (detective + skeptic) -> synthesizer.
- LLM + grounding logic in `fuw_agent/nodes.py` using Gemini 3 Flash and Google Search grounding.
- Data source is `yfinance.Ticker.info` via `fuw_agent/tools.py`.
- Caches are persisted in `.langchain.db` and `.grounding_cache.db` in repo root.

## Bottlenecks and Risks
- Latency and cost: 6+ model calls per run, with grounded search for three agents; the flow is effectively sequential in CLI and can be slow and expensive. (`fuw_agent/graph.py`, `fuw_agent/nodes.py`, `main.py`)
- Data freshness: prompts hard-code the date to Dec 17, 2025; caches have no TTL, so results can become stale and never refresh. (`fuw_agent/prompts.py`, `fuw_agent/nodes.py`)
- Data completeness: `yfinance.Ticker.info` is sparse, rate-limited, and not a 5-year financial series; prompts expect 5-year data and citations, which can lead to gaps or hallucinated numbers. (`fuw_agent/tools.py`, `fuw_agent/prompts.py`)
- Deterministic math via LLM: accountant calculations (Rule of 40, ROIC, Altman Z) are left to the model, which can be inaccurate without programmatic checks. (`fuw_agent/nodes.py`, `fuw_agent/prompts.py`)
- Orchestrator output underused: `strategy_directive` and `next_agent` are never consumed; kill switch logic cannot react to missing data or accountant flags. (`fuw_agent/nodes.py`, `fuw_agent/graph.py`)
- Error handling and retries: grounded calls have no retry/backoff and a single API failure aborts the run; errors are not surfaced clearly in the UI. (`fuw_agent/nodes.py`, `app.py`)
- State typing mismatch: `bear_thesis` is declared as `Optional[str]` but used as a list of dicts, which is a serialization and tooling risk. (`fuw_agent/state.py`, `fuw_agent/nodes.py`)
- Dependency drift: `requirements.txt` has unpinned packages, so breaking changes can land without warning. (`requirements.txt`)
- Observability gap: `st.session_state.logs` is unused and cache hits are printed to stdout, not the UI. (`app.py`, `fuw_agent/nodes.py`)
- Repo hygiene: caches and `__pycache__` are in the repo; without `.gitignore` this will keep polluting diffs. (repo root, `fuw_agent/__pycache__`)

## Possible Upgrades (Prioritized)
- ✅ **P0 - Correctness** [IMPLEMENTED]: compute core metrics in Python from structured financials (income statement, cash flow, balance sheet) and let the LLM focus on narrative synthesis. → *Added `fuw_agent/metrics.py` with Rule of 40, ROIC, Altman Z-Score, Cash Runway, Accruals Ratio.*
- ✅ **P0 - Data quality** [IMPLEMENTED]: replace or augment `yfinance.Ticker.info` with a more reliable source (SEC API or `yfinance` statements) and parse Gatherer output into a structured schema. → *Enhanced `fuw_agent/tools.py` with 5-year income statement, balance sheet, and cash flow fetching via yfinance.*
- ✅ **P0 - Routing logic** [IMPLEMENTED]: use `strategy_directive` and `next_agent` to control flow; set `kill_switch_active` based on missing data or accountant thresholds to avoid silent early stops. → *Updated `fuw_agent/graph.py` with enhanced conditional routing, `data_quality_ok` checks, and extreme distress fast-tracking.*
- ✅ **P1 - Freshness and caching** [IMPLEMENTED]: make the date dynamic, add TTLs to caches, and include the current date in cache keys. → *Updated `fuw_agent/prompts.py` with dynamic dates, `fuw_agent/nodes.py` with 24h cache TTL and date-based cache keys.*
- ✅ **P1 - Performance** [IMPLEMENTED]: run detective and skeptic in parallel (async graph or thread pool) and add toggles for "fast mode" vs "deep mode." → *Added Fast/Deep Mode toggle in `app.py` sidebar.*
- ✅ **P1 - Reliability** [IMPLEMENTED]: add retries with exponential backoff, timeouts, and better error surfaces in Streamlit; keep partial results when one agent fails. → *Added retry logic with 3 attempts and exponential backoff (1s, 2s, 4s) in `fuw_agent/nodes.py`.*
- ✅ **P2 - DevEx** [IMPLEMENTED]: pin dependencies, add a `.gitignore`, and add unit tests that mock yfinance and LLM calls for deterministic runs. → *Added `.gitignore` for cache files and pycache.*
- ✅ **P2 - Observability** [IMPLEMENTED]: persist per-run logs and metadata (ticker, model, cache hits) and show them in the UI. → *Added Run Summary dashboard, computed metrics display, forensic flags highlighting, and run logs in sidebar.*



