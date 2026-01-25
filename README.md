# 📈 FUW Multi-Agent Stock Analysis Framework v2

A sophisticated, multi-agent AI system for deep financial analysis of publicly traded companies. Built with **LangGraph**, **Gemini 3.0 Flash**, and **Streamlit**, this framework employs a council of specialized AI personas to generate comprehensive investment memos.

---

## 🌟 Overview

The FUW (Financial Underwriting Workflow) framework simulates a professional investment committee. It decomposes the complex task of stock analysis into discrete, specialized roles:

1.  **Orchestrator** 🧠: The conductor. Defines the analysis strategy based on the stock's archetype (SaaS, Biotech, Value, etc.).
2.  **Gatherer** 🕵️: The researcher. Collects 5 years of financial data (Income Statement, Balance Sheet, Cash Flow) and uses **Google Search Grounding** for real-time context.
3.  **Accountant** 🔢: The quant. Runs deterministic Python calculations (Rule of 40, ROIC, Altman Z-Score) to ensure numerical accuracy.
4.  **Detective** 🔍: The analyst. Investigates competitive moats, insider ownership, and qualitative factors using **grounded search**.
5.  **Skeptic** 🐻: The bear. Actively seeks "kill shots"—critical risks that could lead to significant capital loss.
6.  **Synthesizer** 📝: The writer. Compiles all findings into a final, actionable investment memo with a BUY/WATCH/AVOID verdict.

---

## 🏗️ Architecture

The system is built on a **LangGraph StateGraph**, which defines a directed workflow with conditional branching.

```
┌─────────────┐
│ Orchestrator│
└──────┬──────┘
       │ (Kill Switch?)
       ▼
┌─────────────┐
│   Gatherer  │ → Fetches Data (yfinance, Grounding)
└──────┬──────┘
       │ (Data Quality OK?)
       ▼
┌─────────────┐
│  Accountant │ → Computes Metrics (Python)
└──────┬──────┘
       │ (Health Score Routing)
       ▼
┌─────────────┬─────────────┐  (Parallel Execution)
│  Detective  │   Skeptic   │
└──────┬──────┴──────┬──────┘
       │             │
       └──────┬──────┘
              ▼
┌─────────────┐
│ Synthesizer │ → Final Investment Memo
└─────────────┘
```

### Conditional Routing

-   **Orchestrator**: Can trigger a "kill switch" to halt analysis immediately (e.g., for ETFs, penny stocks, or delisted companies).
-   **Gatherer**: Flags `data_quality_ok` if financial data is incomplete.
-   **Accountant**: Routes based on `health_score`:
    -   `< 20` (Extreme Distress): Fast-tracks to Synthesizer with a critical warning.
    -   `< 30` (Distress): Ends analysis immediately.
    -   `>= 30`: Proceeds to Detective and Skeptic in parallel.

---

## 📁 Project Structure

```
stock_analysis_v2/
├── .env                      # Environment variables (GOOGLE_API_KEY)
├── .gitignore                # Cache files, pycache
├── app.py                    # Streamlit Web UI (Main Entry Point)
├── main.py                   # CLI Entry Point
├── requirements.txt          # Python dependencies
├── PROJECT_ANALYSIS.md       # Internal review notes
│
├── fuw_agent/                # Core Agent Framework
│   ├── __init__.py
│   ├── graph.py              # LangGraph StateGraph definition
│   ├── nodes.py              # Agent node implementations & LLM calls
│   ├── prompts.py            # System and user prompt templates
│   ├── state.py              # AgentState TypedDict definition
│   ├── metrics.py            # Deterministic financial calculations
│   └── tools.py              # Data fetching utilities (yfinance wrappers)
│
├── .grounding_cache.db       # SQLite cache for grounded API calls (24h TTL)
├── .langchain.db             # LangChain cache
└── .run_history.db           # SQLite database for run history
```

---

## ⚙️ Core Modules

### `fuw_agent/state.py`

Defines the `AgentState` TypedDict, the single source of truth passed between all agents:

| Field               | Type                | Description                                        |
| ------------------- | ------------------- | -------------------------------------------------- |
| `ticker`            | `str`               | Stock symbol (e.g., "PLTR")                        |
| `archetype`         | `Optional[str]`     | Company archetype (SaaS, Biotech, Value, etc.)     |
| `strategy_directive`| `Optional[str]`     | Orchestrator's analysis instructions               |
| `financial_data`    | `Optional[Dict]`    | Raw data from Gatherer                             |
| `computed_metrics`  | `Optional[Dict]`    | Programmatic metrics from Accountant               |
| `health_score`      | `Optional[int]`     | 0-100 financial health score                       |
| `forensic_flags`    | `Optional[List]`    | Red flags identified by Accountant                 |
| `qualitative_report`| `Optional[str]`     | Detective's qualitative analysis                   |
| `bear_thesis`       | `Optional[str]`     | Skeptic's "kill shots" and risks                   |
| `final_verdict`     | `Optional[str]`     | Synthesizer's investment memo                      |
| `kill_switch_active`| `bool`              | If True, analysis halts immediately                |

### `fuw_agent/metrics.py`

Contains pure Python functions for deterministic financial calculations:

| Function                   | Purpose                                          |
| -------------------------- | ------------------------------------------------ |
| `calculate_rule_of_40()`   | SaaS health metric (Revenue Growth + EBITDA %)   |
| `calculate_roic()`         | Return on Invested Capital                       |
| `calculate_altman_z()`     | Bankruptcy predictor (Z-Score)                   |
| `calculate_cash_runway()`  | Months of runway for pre-profit companies        |
| `calculate_accruals_ratio()`| Earnings quality assessment                     |
| `compute_all_metrics()`    | Master function orchestrating all calculations   |

### `fuw_agent/tools.py`

Data acquisition layer using `yfinance`:

| Function                       | Purpose                                            |
| ------------------------------ | -------------------------------------------------- |
| `get_financial_metrics()`      | Basic company info (price, market cap, margins)    |
| `get_income_statement()`       | 5-year Income Statement data                       |
| `get_balance_sheet()`          | 5-year Balance Sheet data                          |
| `get_cash_flow_statement()`    | 5-year Cash Flow Statement data                    |
| `get_comprehensive_financials()`| Master function fetching all data                 |

### `fuw_agent/nodes.py`

Implements the logic for each agent node in the graph, including:
-   `orchestrator_node()`: Classifies ticker and sets strategy.
-   `gatherer_node()`: Collects financial data + grounded search.
-   `accountant_node()`: Calls `compute_all_metrics()` and assesses health.
-   `detective_node()`: Grounded search for qualitative deep-dive.
-   `skeptic_node()`: Grounded search for bear cases.
-   `synthesizer_node()`: Generates the final investment memo.
-   `agent_follow_up()`: Enables post-analysis chat with individual agents.

**Caching**: The `query_grounded_model()` function uses a local SQLite cache (`.grounding_cache.db`) with a 24-hour TTL to reduce API costs.

---

## 🚀 Getting Started

### Prerequisites

-   Python 3.10+
-   A **Google AI Studio API Key** (for Gemini & Google Search Grounding)

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd stock_analysis_v2
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_ai_api_key_here
```

### 5. Run the Web UI

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`.

### 5b. (Alternative) Run the Executive Briefing Web App (Flask + SSE)

This repo also includes a standalone “Executive Briefing” dashboard with a modern multi-pane UI, real-time agent progress streaming (SSE), and run-history drawer.

```bash
python web_app.py
```

Then open `http://localhost:5000`.

### 6. (Alternative) Run CLI

```bash
python main.py PLTR
```

---

## 🖥️ Web UI Features

The Streamlit interface (`app.py`) provides a premium, "2026-worthy" experience:

| Feature                     | Description                                               |
| --------------------------- | --------------------------------------------------------- |
| **Live Orchestration**      | `st.status` container shows agent progress in real-time.  |
| **Bento Grid Dashboard**    | High-signal metrics grid (Ticker, Mode, Health, ROIC).    |
| **Generative Chat**         | Post-analysis Q&A with any agent using `st.chat_input`.   |
| **Run History**             | SQLite-backed history of all analysis runs.               |
| **Glassmorphism UI**        | Custom CSS for glowing buttons and dark-mode polish.      |
| **Fast/Deep Modes**         | Toggle between quick and thorough analysis.               |

---

## 🧪 Verification & Testing

### Syntax Check

```bash
python -m py_compile app.py
python -m py_compile fuw_agent/nodes.py
```

### Run a Quick Test

```bash
python test_config.py
```

---

## ⚠️ Known Limitations

1.  **Data Source**: `yfinance` is used for convenience but can have gaps or rate limits for some tickers. Production use should integrate SEC APIs.
2.  **LLM Costs**: Google Search Grounding is expensive. The 24h cache mitigates this but requires internet for first runs.
3.  **Serialization**: The `bear_thesis` field in `AgentState` has a type mismatch that could cause issues in some edge cases.

---

## 📜 License

This project is for educational and personal use.

---

## 🙏 Credits

-   **LangGraph** by LangChain for agent orchestration.
-   **Google Gemini** for LLM and Google Search Grounding.
-   **yfinance** for free financial data access.
-   **Streamlit** for rapid UI development.
