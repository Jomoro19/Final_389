# USDA Rural Development Web Analytics — Data Dictionary

## Source & status

This project uses **two real datasets**:

| File | Source | Status | Use |
|---|---|---|---|
| `data/raw/top-downloads-30-days.csv` | analytics.usa.gov / Digital Analytics Program (DAP) — public USDA-wide feed | **Real** | System-wide section: top file downloads across the USDA digital ecosystem. |
| `data/raw/rd_pages_real.csv` | Long-format conversion of `DATA USDA.csv` (GA4 export from Looker Studio "Free form" report). Date range: 2025-01-21 → 2026-01-21. | **Real** — provided by Team 12 | Rural Development page-level engagement: clustering, friction, segmentation. |
| `data/processed/rd_pages_clean.csv` | Cleaned `rd_pages_real.csv` | Derived | Input to feature engineering and clustering. |
| `data/processed/rd_features.csv` | Output of `04_features.py` | Derived | Page-level engineered features (Engagement Score, Friction Index). |
| `data/processed/rd_segments.csv` | Output of `05_clustering.py` | Derived | Page-level cluster assignments and segment names. |
| `data/processed/opportunities.csv` | Output of `06_underserved.py` | Derived | Per-page opportunity scores, recommended actions, impact, priority. |
| `data/raw/rd_pages_synth.csv` | Output of `01_generate_data.py` (deprecated; calibrated synthetic) | Reference only | Kept for fallback / methodology demonstration when real data is unavailable. |

> **Pivot note.** This project initially used a calibrated synthetic dataset because the public DAP feeds at analytics.usa.gov do not expose page-level engagement metrics for the rd.usda.gov subdomain. The team subsequently provided the real GA4 export (~10.4M sessions across ~1,090 pages over 13 months), which is now the basis for all RD-section analysis. The synthetic generator (`01_generate_data.py`) is kept in the repo as documentation of the approach, but the live pipeline reads `rd_pages_real.csv`.

## Source schema — the GA4 export

The original `DATA USDA.csv` is a Looker Studio "Free form" wide-format export with this layout:

```
Row 0-3 : title comments + date range (20250121-20260121)
Row 5   : device-category band header
Row 6   : metric column names
Row 8   : grand totals (skipped)
Row 9+  : 100,000 page × month × day × country rows
```

Each row contains **5 dimension columns** and **45 metric columns** = 9 metrics × 5 device blocks (desktop, mobile, tablet, smart_tv, totals):

- Active users, Event count, Sessions, Views per session, Average session duration, Bounce rate, Exits, Returning users, Total users.

`01_ingest_real_data.py` melts this into long format (one row per page × month × day × country × device) and drops zero-session rows.

## Schema — `rd_pages_clean.csv` (long format used by the pipeline)

| Column | Type | Description |
|---|---|---|
| `month` | datetime (YYYY-MM-01) | Reporting month (Jan 2025 – Jan 2026). For Month=1, year is 2026 if Day≤20, else 2025. |
| `program_area` | category | RD program: classified from URL path. 12 categories: Single Family Housing, Multi-Family Housing, Business Programs, Energy Programs, Community Facilities, Water & Environmental, Electric Programs, Telecommunications, Lenders & Partners, Forms & Resources, Navigation, Disaster Assistance. |
| `page_title` | string | Display title of the page (cleaned of " \| Rural Development" suffix). |
| `page_path` | string | URL path (lower-cased). |
| `page_type` | category | Functional role: hub, landing, info, application, reference, training, contact. Classified from URL path. |
| `device_category` | category | desktop, mobile, tablet, smart_tv. |
| `country` | string | Country of the visitor (United States dominant). |
| `state` | string | Reserved for future use; blank in this export. |
| `sessions` | int | GA4 sessions for that page × month × day × device. |
| `page_views` | int | Total page views (= sessions × views_per_session). |
| `bounce_rate` | float [0–1] | GA4 bounce rate. |
| `avg_session_duration_s` | float | Mean session length in seconds. Outliers > 1h clipped. |
| `views_per_session` | float | Navigation depth. |
| `event_count` | int | Total interactions. |
| `events_per_session` | float | Engagement intensity. |
| `returning_users` | int | Sessions from returning visitors. |
| `returning_user_ratio` | float [0–1] | returning_users / total_users. |
| `exits` | int | Sessions that ended on this page. |

## Engineered features — `rd_features.csv`

Added by `notebooks/04_features.py` after weighted-mean aggregation to page level (across months and devices, with mobile/desktop deltas preserved):

| Feature | Formula | Interpretation |
|---|---|---|
| `exit_ratio` | `exits / sessions` | Probability a session ends on this page. |
| `engagement_score` | min-max scale of `avg_session_duration_s`, `views_per_session`, `events_per_session`, `returning_user_ratio` (equal weights) → 0–100 | Composite stickiness. Inspired by Peterson & Carrabis (2008). |
| `friction_index` | `100 × (0.45·bounce_rate + 0.35·exit_ratio + 0.20·(1 − engagement_score/100))` | Higher = more navigation friction. Weights inspired by Nielsen Norman "pogo-sticking" + GSA self-service guidance. |
| `mobile_desktop_engagement_delta` | desktop − mobile engagement proxy at page level | Positive ≫ 0 ⇒ mobile users are underserved on that page. |
| `mobile_desktop_bounce_delta` | mobile − desktop bounce | Positive ⇒ mobile bounce penalty. *Real-data finding: average is slightly negative.* |

## Engineered features — `rd_segments.csv`

Added by `notebooks/05_clustering.py`:

| Column | Description |
|---|---|
| `cluster_id` | K-Means cluster ID (0…K-1). `−1` for Long-Tail bucket (pages with < 500 sessions over the year). |
| `segment_name` | Business label assigned post-hoc. |
| `service_tier` | Roll-up: Well-Served / Moderately Served / Underserved / Long-Tail. |

## Clustering decisions

- **Pages clustered:** 491 (those with ≥ 500 sessions over the full year). Long-tail pages (< 500 sessions, n = 608) are bucketed separately and excluded from the K-selection.
- **K selected:** 5, by silhouette + elbow within the interpretability range [3, 5].
- **Silhouette:** ~0.36 (acceptable given heterogeneous page taxonomy).
- **Robustness:** K-Means ↔ Agglomerative mean per-row dominant overlap = ~0.84.

## Reproducibility

- `random_state = 42` used throughout (`numpy`, `sklearn`).
- Pipeline (run from `repo/`):
  1. `python notebooks/01_ingest_real_data.py` — parse the GA4 export.
  2. `python notebooks/02_clean.py`
  3. `python notebooks/03_eda.py`
  4. `python notebooks/04_features.py`
  5. `python notebooks/05_clustering.py`
  6. `python notebooks/06_underserved.py`
  7. `python notebooks/07_build_deck.py` — regenerate the executive deck.
  8. `python notebooks/08_build_booklet.py` — regenerate the briefing booklet.
