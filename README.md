# Sprint 1 · Data Analyst — Place Laurier Due Diligence (Marché Nordique Capital)

**420-977-VA · AI Development Project · LEA.EU Data Science & AI · Vanier College**  
Student: Meryem Zehra Melal (Student ID: 6412847) · Instructor: Steve Ataky, Ph.D.  
GitHub Repository: https://github.com/meryemzehramelal/sprint1-place-laurier-meryem-zehra-melal

---

## Executive Snapshot
- **Audited GMV (2024–2025):** **18.18 M\$** across **71,695 sales orders** (raw export overstated GMV by **+18.5 % / +4.14 M\$** due to 19 defect types documented in `data/cleaning_log.csv`).
- **Growth:** **+25.7 % YoY** (8.06 M\$ → 10.13 M\$; seasonally adjusted trend **+1.9 %/month**), pure volume growth with flat **254 \$** AOV.
- **Key Traps Uncovered:**
  - **Simpson's Paradox (Q14):** Laurier in-house fulfilment looks slower overall (5.38 d vs 5.05 d), but is **faster in all 14 Québec regions** (-0.63 d adjusted, up to -1.7 d remote) because it handles 33 % remote volume vs 3 % for sellers.
  - **Eligibility Selection (Q18):** *Paiement en 4* (BNPL) looks 2.2× larger naively (494 \$ vs 220 \$) only because orders < 150 \$ are ineligible; among ≥ 150 \$ orders, baskets are identical (494 \$ vs 489 \$, Cliff's δ = 0.004).
  - **Welcome Promo Trap (Q7):** `BIENVENUE10` acquires 35 % of new buyers, but they repeat **-10.8 pts less** within 180 days (17.6 % vs 28.3 %, RR 0.62).
  - **Seller Governance Collapse (Q11):** #3 seller `S1121` (3.8 % of GMV) ran **99.9 % late** for 6 consecutive months in H2 2025 without intervention.

---

## Repository Contents

```
1-Data Analyst/
├── README.md                                   ← reproduction guide, Law 25 note, GCP comparison
├── .gitignore                                  ← excludes .env, .venv, caches & instructor files
├── requirements.txt                            ← pinned Python dependencies
├── .env.example                                ← copy to .env to connect to Neon PostgreSQL
├── Dockerfile / .dockerignore                  ← Cloud Run container definition (stretch goal)
├── data/
│   ├── raw/                                    ← 7 raw CSV exports (untouched)
│   ├── processed/fact_orders.{csv,parquet}     ← cleaned order-level fact table (75,000 × 38)
│   └── cleaning_log.csv                        ← 19 documented defect types with counts & actions
├── docs/
│   ├── executive_summary.pdf                   ← 1-page board memo (EN + FR key figures table)
│   └── deploy_guide.md                         ← GCP deployment reference (Path A & Path B)
├── sql/
│   ├── schema.sql                              ← Postgres DDL for laurier_raw / laurier
│   └── eda_queries.sql                         ← 9 PostgreSQL EDA & fact-table queries
├── src/
│   ├── data_access.py                          ← load_tables() / sql() (Neon or CSV fallback)
│   └── load_to_neon.py                         ← Neon COPY loader
├── notebooks/
│   ├── 00_student_template.ipynb               ← original starter template
│   └── eda_place_laurier.ipynb                 ← FULLY EXECUTED deliverable notebook
├── reports/
│   ├── key_figures.json                        ← traceable KPIs exported by the notebook
│   └── figures/                                ← 22 saved charts (EDA + Q1–Q20)
├── app/
│   └── dashboard.py                            ← Streamlit executive dashboard (5 decisive views)
├── tools/
│   ├── build_notebook.py                       ← rebuilds & executes eda_place_laurier.ipynb
│   └── build_exec_summary.py                   ← rebuilds the 1-page PDF from key_figures.json
└── tests/
    └── test_data_quality.py                    ← raw-package integrity tests (pytest -q)
```

---

## Reproduce From a Fresh Clone

```bash
# 1. Create virtual environment & install dependencies
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install duckdb reportlab pytest

# 2. Optional: configure Neon PostgreSQL (if omitted, local CSVs + DuckDB are used automatically)
cp .env.example .env
# edit .env and set DATABASE_URL="postgresql://student_ro:PASSWORD@ep-xxx.neon.tech/laurier?sslmode=require"

# 3. Verify raw package integrity
pytest -q

# 4. Run the full notebook (generates data/cleaning_log.csv, data/processed/fact_orders.csv,
#    reports/figures/*.png and reports/key_figures.json)
python tools/build_notebook.py
# or open interactively: jupyter lab notebooks/eda_place_laurier.ipynb

# 5. Regenerate the 1-page Executive Summary PDF (traceable to reports/key_figures.json)
python tools/build_exec_summary.py

# 6. Launch the Streamlit dashboard locally (stretch goal)
streamlit run app/dashboard.py
```

---

## Law 25 (Québec Privacy) Statement
The raw `customers` table contains personal attributes (`city`, `postal_fsa`, `language_pref`). In compliance with Québec's **Law 25**:
- All charts, tables, SQL summaries, the Executive Summary PDF and the Streamlit dashboard present **aggregated metrics only** — no customer-level rows are published or displayed.
- The exported fact table (`data/processed/fact_orders.csv`) strips `city` and `postal_fsa`, retaining only the pseudonymous `customer_id` and broad `region` needed for aggregate analytics.

---

## AI-Use Statement
AI tools were used in an advisory and guidance capacity during this sprint — mainly to structure the workflow, double-check statistical test choices and edge cases, refine chart formatting, and review the clarity of the written takeaways. All analyses were run directly on the provided Place Laurier dataset, cross-checked between SQL and pandas, and verified to ensure full understanding of every calculation and conclusion.

---

## Stretch Goal — GCP Deployment Comparison (Path A vs Path B)
See [`docs/deploy_guide.md`](docs/deploy_guide.md) for the exact `gcloud` commands. Both `app/dashboard.py` and `Dockerfile` / `.dockerignore` are included and ready to deploy.

| Criterion | Path A — Compute Engine VM (no Docker) | Path B — Cloud Run (with Docker) |
|---|---|---|
| **Steps done by hand** | Provision VM, open firewall TCP 8501, SSH in, install `python3-venv` & `git`, clone repo, build venv, create `.env`, write & enable `systemd` service | Write `Dockerfile` + `.dockerignore`, enable Cloud Run & Artifact Registry APIs, run single `gcloud run deploy --source .` |
| **Time to redeploy after code change** | ~3–5 min (SSH, `git pull`, `pip install`, `systemctl restart dashboard`) | ~2–3 min automated build & zero-downtime revision rollout |
| **Monthly cost estimate** | ~\$12–15/mo (`e2-small` running 24/7 even when idle) | ~\$0–2/mo (scales to zero when unused; free tier covers low traffic) |
| **Host Python / OS upgrade risk** | High — OS/Python updates on the VM can break the venv or system libraries | Low — Python 3.12 and exact pip dependencies are pinned inside the immutable container image |
| **Where the secret (`DATABASE_URL`) lives** | `.env` file on the VM filesystem (must manage file permissions manually) | Cloud Run environment variable or GCP Secret Manager (`--set-secrets`), never baked into the image |
