# Regulatory Change Monitor

> **AI-powered financial regulatory intelligence platform** that automatically tracks new regulations from 7+ official sources, maps them to your internal control library using Claude AI, and flags compliance gaps with remediation recommendations.

Built as a portfolio project demonstrating **Deloitte Financial Services** consulting capabilities — specifically regulatory compliance, risk management, and AI/ML implementation.

---

## What It Does

```
┌─────────────────────────────────────────────────────────────┐
│  SCRAPING LAYER          AI ANALYSIS LAYER      OUTPUTS      │
│  ─────────────          ──────────────────      ───────      │
│  Federal Reserve    →   Plain-language      →   Dashboard    │
│  SEC                    summary                 CLI reports  │
│  OCC                →   Impact assessment   →   Excel export │
│  FDIC                   (Critical/High/...) →   REST API     │
│  CFPB               →   Control mapping                      │
│  FinCEN                 (AI relevance score)                  │
│  CFTC               →   Gap detection                        │
│                         + remediation recs                   │
└─────────────────────────────────────────────────────────────┘
```

---

## Quickstart

### 1. Clone & Enter the Project

```bash
git clone https://github.com/YOUR_USERNAME/regulatory-change-monitor.git
cd regulatory-change-monitor
```

### 2. Create a Virtual Environment

```bash
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# macOS/Linux
python -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

```bash
copy .env.example .env          # Windows
# cp .env.example .env          # macOS/Linux
```

Open `.env` and add your **Anthropic API key**:

```
ANTHROPIC_API_KEY=sk-ant-...
```

Get a key at [console.anthropic.com](https://console.anthropic.com).

### 5. Initialize Database & Seed Controls

```bash
python main.py setup
```

This creates the SQLite database and loads 20 realistic financial controls covering:
Capital, Liquidity, AML/BSA, Consumer Protection, Market Risk, Operational Risk, Cybersecurity, and more.

### 6. Run the Pipeline (test with 3 items)

```bash
python main.py run --limit 3
```

This will:

- Scrape all 7 regulatory sources
- Pick 3 new items
- Run AI analysis on each (summary → impact → control mapping → gap detection)
- Save everything to the database

### 7. View the Dashboard

```bash
python main.py dashboard
```

Open [http://localhost:8050](http://localhost:8050) in your browser.

---

## CLI Commands

| Command                                   | Description                |
| ----------------------------------------- | -------------------------- |
| `python main.py setup`                    | Init DB + seed 20 controls |
| `python main.py run`                      | Run full pipeline          |
| `python main.py run --limit 5`            | Process only 5 new items   |
| `python main.py run --dry-run`            | Analyze without saving     |
| `python main.py dashboard`                | Launch visual dashboard    |
| `python main.py stats`                    | DB statistics summary      |
| `python main.py gaps`                     | List open compliance gaps  |
| `python main.py gaps --severity Critical` | Filter by severity         |
| `python main.py export`                   | Export to Excel            |

---

## Automated Scheduling

Run the scheduler to automatically fetch new regulations every 6 hours:

```bash
python scheduler.py
```

Configure the interval in `.env`:

```
SCRAPE_INTERVAL_HOURS=6
```

---

## Regulatory Sources

| Source          | Coverage                                         |
| --------------- | ------------------------------------------------ |
| Federal Reserve | Monetary policy, prudential supervision          |
| SEC             | Securities, markets, disclosure                  |
| OCC             | National bank supervision, interpretive letters  |
| FDIC            | Deposit insurance, Financial Institution Letters |
| CFPB            | Consumer financial protection, UDAAP             |
| FinCEN          | AML, BSA, beneficial ownership                   |
| CFTC            | Derivatives, futures, commodities                |

---

## AI Analysis Pipeline (Claude)

Each regulatory update goes through 4 AI steps:

1. **Summarization** — Plain-language 2-3 sentence summary + key changes
2. **Impact Assessment** — Critical/High/Medium/Low rating with rationale
3. **Control Mapping** — Matches regulation to relevant controls with 0–1.0 relevance scores
4. **Gap Detection** — Identifies what existing controls are missing + remediation recommendations

---

## Technologies

- **AI:** Anthropic Claude (claude-opus-4-5)
- **Scraping:** feedparser, BeautifulSoup, requests
- **Database:** SQLAlchemy ORM + SQLite (swappable to PostgreSQL)
- **Dashboard:** Dash + Plotly + Dash Bootstrap Components
- **CLI:** Typer + Rich
- **Scheduling:** APScheduler
- **Data:** Pandas, openpyxl

---

## Deloitte Relevance

This project mirrors real Deloitte Financial Services engagements:

- **Regulatory Change Management** — Core service offering tracking Basel, Dodd-Frank, CFPB rulemaking
- **Control Library Mapping** — RCSA and control testing automation
- **Compliance Gap Assessment** — Pre-examination readiness
- **AI in Risk & Compliance** — Deloitte's AI-powered RegTech offerings
- **FS Sectors:** Banking, Capital Markets, Insurance
