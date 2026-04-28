"""
01_ingest_real_data.py
----------------------
Parse the REAL Rural Development GA4 export ("DATA USDA.csv") and
convert from the wide format (device blocks side-by-side) to the long
format the rest of the pipeline expects.

Source schema (exported from GA4 / Looker Studio "Free form" report):
    Row 0-3: title comments + date range
    Row 5: device-category header row (each block of 9 columns is a device)
    Row 6: column-name header row
    Row 7: blank
    Row 8: grand total row
    Row 9+: page × month × day × country rows

Per-device blocks (9 metrics each, repeated for desktop / mobile / tablet
/ smart_tv / Totals):
    Active users, Event count, Sessions, Views per session,
    Average session duration, Bounce rate, Exits, Returning users,
    Total users.

Output:
    data/raw/rd_pages_real.csv  -- long format, mirrors rd_pages_synth schema
"""
from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

SRC = Path("/sessions/admiring-happy-hamilton/mnt/USDA/DATA USDA.csv")

# Device → starting column index (0-based) in the wide layout
DEVICE_COL_START = {
    "desktop": 5,
    "mobile":  14,
    "tablet":  23,
    "smart_tv": 32,
}
METRIC_NAMES = [
    "active_users", "event_count", "sessions",
    "views_per_session", "avg_session_duration_s",
    "bounce_rate", "exits", "returning_users", "total_users",
]
DIM_COLS = {0: "page_title", 1: "Month", 2: "Day", 3: "country", 4: "page_path"}


# ---------------------------------------------------------------------------
# Page-area taxonomy heuristic — maps URL prefix → program area
# ---------------------------------------------------------------------------
PROGRAM_RULES = [
    (r"/programs-services/single-family-housing", "Single Family Housing"),
    (r"single-family-housing",                    "Single Family Housing"),
    (r"/programs-services/multi-family-housing",  "Multi-Family Housing"),
    (r"multi-family-housing",                     "Multi-Family Housing"),
    (r"rural-rental-assistance",                  "Multi-Family Housing"),
    (r"farm-labor-housing",                       "Multi-Family Housing"),
    (r"reconnect|distance-learning|broadband|telecommunications|community-connect",
                                                  "Telecommunications"),
    (r"electric-",                                "Electric Programs"),
    (r"water-|waste-disposal|household-water",    "Water & Environmental"),
    (r"community-facilities|tribal-college",      "Community Facilities"),
    (r"energy|biofuel|reap",                      "Energy Programs"),
    (r"business|cooperative|microentrepreneur|value-added", "Business Programs"),
    (r"linc|lender|approved-multi-family",        "Lenders & Partners"),
    (r"forms|handbook|directive|regulation|notice|report|resources",
                                                  "Forms & Resources"),
    (r"disaster|recovery",                        "Disaster Assistance"),
    (r"state-office|contact",                     "Navigation"),
    (r"newsroom|news-release|about-rd|careers",   "Navigation"),
]


def classify_program(path: str, title: str) -> str:
    s = (str(path) + " " + str(title)).lower()
    for pat, label in PROGRAM_RULES:
        if re.search(pat, s):
            return label
    return "Navigation"


def classify_page_type(path: str, title: str) -> str:
    s = (str(path) + " " + str(title)).lower()
    if path == "/" or path == "":
        return "hub"
    if "how-to-apply" in s or "/login" in s or "application" in s:
        return "application"
    if "training" in s or "linc" in s:
        return "training"
    if "contact" in s or "state-office" in s:
        return "contact"
    if "/forms" in s or "/handbook" in s or "/regulation" in s or "/notice" in s:
        return "reference"
    if "eligibility" in s or "income-limits" in s or "lenders" in s:
        return "reference"
    if path.count("/") <= 2 and "programs-services" in path:
        return "hub"
    if "programs-services" in path:
        return "landing"
    return "info"


def main() -> None:
    print(f"Reading {SRC} ({SRC.stat().st_size/1e6:.1f} MB)")

    # Skip the first 9 rows (comments + headers + grand-total row)
    raw = pd.read_csv(SRC, header=None, skiprows=9, low_memory=False)
    raw = raw.iloc[:, :-1]  # drop trailing empty col 50
    print(f"Wide shape: {raw.shape}")

    # Build long-format rows — one per (page,month,day,country,device)
    out_rows = []
    for device, start in DEVICE_COL_START.items():
        block = raw.iloc[:, [0, 1, 2, 3, 4] + list(range(start, start + 9))].copy()
        block.columns = ["page_title", "Month", "Day", "country", "page_path"] + METRIC_NAMES
        block["device_category"] = device
        out_rows.append(block)

    df = pd.concat(out_rows, ignore_index=True)
    print(f"Long shape (incl. zero-session rows): {df.shape}")

    # Coerce numerics, fill NaN -> 0
    for c in METRIC_NAMES:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)

    # Filter out rows with no sessions for that device
    df = df[df["sessions"] > 0].copy()
    print(f"After dropping zero-session rows: {df.shape}")

    # Build a "month" tag (YYYY-MM). The export window is 2025-01-21 → 2026-01-21,
    # so for Month=1 we set the year based on day:
    def to_month_tag(row):
        m = int(row["Month"]); d = int(row["Day"])
        if m == 1 and d <= 20:
            year = 2026
        else:
            year = 2025
        return f"{year}-{m:02d}"
    df["month"] = df.apply(to_month_tag, axis=1)

    # Clean page_title: strip the " | Rural Development" suffix
    df["page_title"] = (df["page_title"].astype(str)
                        .str.replace(r"\s*\|\s*Rural Development\s*$", "", regex=True)
                        .str.strip())

    # Lower-case page paths
    df["page_path"] = df["page_path"].astype(str).str.lower().str.strip()

    # Program area + page type
    df["program_area"] = df.apply(
        lambda r: classify_program(r["page_path"], r["page_title"]), axis=1)
    df["page_type"] = df.apply(
        lambda r: classify_page_type(r["page_path"], r["page_title"]), axis=1)

    # State column (blank — not in this export)
    df["state"] = ""

    # Derive views per session × sessions = page_views (re-derive for safety)
    df["page_views"] = (df["sessions"] * df["views_per_session"]).round().astype(int)
    df["events_per_session"] = (df["event_count"] / df["sessions"].clip(lower=1)).round(3)
    df["returning_user_ratio"] = (df["returning_users"] / df["total_users"].clip(lower=1)).round(4)

    # Final column order matches synthetic schema
    cols = ["month", "program_area", "page_title", "page_path", "page_type",
            "device_category", "country", "state",
            "sessions", "page_views", "bounce_rate", "avg_session_duration_s",
            "views_per_session", "event_count", "events_per_session",
            "returning_users", "returning_user_ratio", "exits"]
    df = df[cols]

    out = RAW / "rd_pages_real.csv"
    df.to_csv(out, index=False)
    print(f"\nWrote {len(df):,} rows to {out}")
    print(f"Total sessions: {int(df['sessions'].sum()):,}")
    print(f"Distinct pages: {df['page_path'].nunique():,}")
    print(f"Distinct months: {df['month'].nunique()}")
    print(f"\nDevice distribution:")
    print(df.groupby("device_category")["sessions"].sum().sort_values(ascending=False))
    print(f"\nProgram area distribution (sessions):")
    print(df.groupby("program_area")["sessions"].sum().sort_values(ascending=False))


if __name__ == "__main__":
    main()
