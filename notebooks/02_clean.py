"""
02_clean.py
-----------
Clean and QA the raw RD page-level dataset and produce a tidy
processed file used by all downstream notebooks.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)


def main() -> None:
    src = RAW / "rd_pages_real.csv" if (RAW / "rd_pages_real.csv").exists() else RAW / "rd_pages_synth.csv"
    print(f"Loading {src.name}")
    df = pd.read_csv(src)

    print(f"Raw shape: {df.shape}")

    # ----- Type coercion ------------------------------------------------------
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m")
    for col in ["sessions", "page_views", "event_count", "returning_users", "exits"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    for col in ["bounce_rate", "avg_session_duration_s", "views_per_session",
                "events_per_session", "returning_user_ratio"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # ----- QA checks ----------------------------------------------------------
    issues = []
    # 1. ratios in [0,1]
    for c in ["bounce_rate", "returning_user_ratio"]:
        bad = df[(df[c] < 0) | (df[c] > 1)]
        if len(bad):
            issues.append(f"{c}: {len(bad)} rows out of [0,1]")
    # 2. sessions positive
    bad = df[df["sessions"] <= 0]
    if len(bad):
        issues.append(f"sessions <= 0: {len(bad)} rows")
    # 3. duration sane
    bad = df[(df["avg_session_duration_s"] < 0) | (df["avg_session_duration_s"] > 3600)]
    if len(bad):
        issues.append(f"avg_session_duration_s out of [0,3600]: {len(bad)} rows")

    # ----- Drop rows with insufficient signal --------------------------------
    before = len(df)
    df = df[df["sessions"] >= 5].copy()
    print(f"Dropped {before - len(df)} rows with sessions<5")

    # Clip extreme outliers in session duration (long-idle tabs)
    n_clip = (df["avg_session_duration_s"] > 3600).sum()
    df.loc[df["avg_session_duration_s"] > 3600, "avg_session_duration_s"] = 3600
    if n_clip:
        print(f"Clipped {n_clip} rows with avg_session_duration > 1h to 3600s")

    # ----- Standardise text ---------------------------------------------------
    df["program_area"] = df["program_area"].str.strip()
    df["page_path"] = df["page_path"].str.strip().str.lower()

    # ----- Save ---------------------------------------------------------------
    out_file = OUT / "rd_pages_clean.csv"
    df.to_csv(out_file, index=False)

    qa_file = OUT / "qa_report.md"
    qa_file.write_text(
        "# QA Report\n\n"
        f"- Source file: `{src.name}`\n"
        f"- Final shape: {df.shape[0]:,} rows × {df.shape[1]} cols\n"
        f"- Date range: {df['month'].min().date()} to {df['month'].max().date()}\n"
        f"- Distinct pages: {df['page_path'].nunique()}\n"
        f"- Distinct program areas: {df['program_area'].nunique()}\n"
        f"- Devices: {sorted(df['device_category'].unique())}\n"
        f"- Issues found: {issues if issues else 'None'}\n"
    )
    print(f"Wrote {out_file}")
    print(qa_file.read_text())


if __name__ == "__main__":
    main()
