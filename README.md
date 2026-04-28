# USDA Digital Pathway & AI Insights Suite

**Team 12 · Final Project** — Web Analytics & User Segmentation Study for USDA Rural Development.

This repository contains the full analytical pipeline, the interactive Streamlit application with embedded AI strategy agent, and the source figures and datasets referenced in the executive deck and briefing booklet.

> Live app: <https://final389.streamlit.app>
> GitHub: <https://github.com/Jomoro19/Final_389>

---

## What this project does

We took a 13-month GA4 export from `rd.usda.gov` (≈10.4 M sessions across 1,090 pages) and built an end-to-end pipeline that:

1. **Ingests** the wide-format Looker Studio export and reshapes it to a tidy long format.
2. **Cleans & QAs** the data, producing a transparent quality report.
3. **Engineers** two composite features — *Engagement Score* (0–100) and *Friction Index* (0–100) — informed by Nielsen Norman Group and GSA self-service guidance.
4. **Segments** pages with K-Means (K = 5, validated against hierarchical clustering with 0.84 row-overlap), rolling clusters up into three executive-grade service tiers (Well-Served / Moderately Served / Underserved).
5. **Prioritises** remediation with an Opportunity Score = sessions × (friction / 100) and assigns High / Medium / Low priority bands.
6. **Surfaces** the findings through a Streamlit app with five views and a strategy agent powered by Anthropic Claude or OpenAI GPT (with a deterministic rule-based fallback).

The full executive write-up is in `../USDA_Briefing_Booklet.pdf`. The presentation deck is `../USDA_Final_Executive_Deck.pdf`.

---

## Repository layout

```
repo/
├── README.md                       ← this file
├── app/
│   ├── app.py                      ← Streamlit application + AI agent
│   ├── requirements.txt            ← runtime dependencies
│   └── .streamlit/config.toml      ← theming
├── data/
│   ├── data_dictionary.md          ← schema + lineage notes
│   ├── raw/
│   │   ├── rd_pages_real.csv       ← real GA4 export (long format)
│   │   ├── rd_pages_synth.csv      ← deprecated synthetic fallback
│   │   └── top-downloads-30-days.csv  ← public DAP feed
│   └── processed/
│       ├── rd_pages_clean.csv      ← cleaned long format
│       ├── rd_features.csv         ← page × engineered features
│       ├── rd_segments.csv         ← cluster assignments + tier
│       ├── opportunities.csv       ← per-page opportunity & action
│       ├── cluster_profile.csv     ← cluster centroid summary
│       ├── system_top_subdomains.csv
│       ├── cluster_summary.md
│       ├── recommendations.md
│       └── qa_report.md
├── figures/                        ← PNGs used in the deck and booklet
│   └── team/                       ← team headshots
└── notebooks/
    ├── 01_generate_data.py         ← (deprecated) synthetic generator
    ├── 01_ingest_real_data.py      ← parses the real GA4 export
    ├── 02_clean.py
    ├── 03_eda.py
    ├── 04_features.py
    ├── 05_clustering.py
    ├── 06_underserved.py
    └── 07_build_deck.py            ← regenerates the executive deck
```

---

## Quick start

### 1. Install dependencies

```bash
cd repo
python -m venv .venv && source .venv/bin/activate
pip install -r app/requirements.txt
```

The pipeline scripts depend on `pandas`, `numpy`, `scikit-learn`, `matplotlib`, and `seaborn`. The app additionally needs `streamlit` and `plotly`. The agent optionally uses `anthropic` or `openai`; install whichever you intend to use.

### 2. Run the app locally

```bash
streamlit run app/app.py
```

The app opens at <http://localhost:8501>. Paste an Anthropic or OpenAI API key in the sidebar to enable the conversational agent (or leave it blank to use the rule-based fallback).

### 3. Reproduce the analysis end-to-end

```bash
python notebooks/01_ingest_real_data.py   # parse GA4 export → rd_pages_real.csv
python notebooks/02_clean.py              # QA, ratio checks, dtype coercion
python notebooks/03_eda.py                # system-wide + RD descriptive figures
python notebooks/04_features.py           # Engagement Score, Friction Index
python notebooks/05_clustering.py         # K-Means + hierarchical robustness
python notebooks/06_underserved.py        # opportunity scores + recommendations
python notebooks/07_build_deck.py         # rebuild the executive deck
```

All scripts use `random_state = 42` for full reproducibility.

---

## Engineered metrics

| Metric | Formula | What it captures |
|---|---|---|
| **Engagement Score** | min-max blend of duration, views/session, events/session, returning ratio (equal weights) → 0–100 | Stickiness |
| **Friction Index** | `100 × (0.45·bounce + 0.35·exit_ratio + 0.20·(1 − engagement/100))` | Composite navigation friction |
| **Opportunity Score** | `sessions × friction_index / 100` | Where remediation moves the needle most |
| **Mobile bounce delta** | `mobile_bounce − desktop_bounce` | Mobile-specific friction (positive = mobile penalty) |

Source weights: Nielsen Norman Group "pogo-sticking" research; GSA digital self-service guidance; Peterson & Carrabis (2008) on engagement composites.

---

## Clustering decisions (one-line summary)

- **Pages clustered:** 491 (sessions ≥ 500 over the year). 599 long-tail pages bucketed separately.
- **K selected:** 5 (silhouette + elbow within interpretability range 3–5; silhouette ≈ 0.36).
- **Robustness:** K-Means ↔ Agglomerative dominant-cluster overlap = 0.84.
- **Service tiers:** Well-Served (1 cluster) · Moderately Served (3 clusters) · Underserved (1 cluster).

Full methodology lives in `data/data_dictionary.md` and in the *Methodology* tab of the app.

---

## Deployment

See `../DEPLOYMENT.md` (Streamlit Community Cloud + Hugging Face Spaces walkthroughs). The current production deployment uses Streamlit Cloud and auto-redeploys on every push to `main`.

---

## Deliverables in this submission

| Item | Location |
|---|---|
| Executive deck (PDF + PPTX) | `../USDA_Final_Executive_Deck.{pdf,pptx}` |
| Briefing booklet (PDF + DOCX) | `../USDA_Briefing_Booklet.{pdf,docx}` |
| Streamlit app | `app/app.py` (live at <https://final389.streamlit.app>) |
| AI strategy agent | embedded in `app/app.py` (sidebar provider switch) |
| Final datasets | `data/processed/*.csv` |
| Source notebooks | `notebooks/*.py` |
| Deployment guide | `../DEPLOYMENT.md` |
| Slide screenshots | `../qa/slide-*.jpg` |

---

## Team 12

| | Name | Major |
|---|---|---|
| | Alejandro Barea | Business Analytics |
| | Jorge Moreno | Business Analytics |
| | Mauricio Tovar | Business Analytics |
| | Andrea Typaldos | Business Analytics |

Prepared for USDA executive review · April 2026.

---

## License & notes

Code: MIT. Data: derived from publicly available DAP feeds (analytics.usa.gov) and a Google Analytics 4 export of `rd.usda.gov` provided to the team for academic use. The GA4 export is included in `data/raw/` solely to support reproducibility of this academic submission.
