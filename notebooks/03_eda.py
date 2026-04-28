"""
03_eda.py
---------
Exploratory analysis:
  Part A — System-wide USDA (real DAP top downloads CSV)
  Part B — Rural Development page-level (synthetic, calibrated)
Outputs charts to figures/.
"""
from pathlib import Path
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
FIG = ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

# Brand palette matching the midterm deck (deep navy + lighter blue)
NAVY = "#0B2545"
BLUE = "#1E6091"
ACCENT = "#A3CEF1"
WARN = "#C44536"
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "axes.spines.right": False,
    "axes.spines.top": False,
    "figure.dpi": 130,
    "savefig.bbox": "tight",
    "savefig.dpi": 160,
})


def save(fig, name: str) -> None:
    out = FIG / f"{name}.png"
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    print(f"  saved {out.name}")


# ---------------------------------------------------------------------------
# Part A — System-wide (REAL DAP downloads CSV)
# ---------------------------------------------------------------------------
def system_wide() -> None:
    print("\n[A] System-wide USDA (real DAP CSV)")
    df = pd.read_csv(RAW / "top-downloads-30-days.csv")
    df.columns = [c.strip() for c in df.columns]

    # Subdomain extraction
    df["subdomain"] = df["page"].astype(str).str.extract(r"^([a-zA-Z0-9_.-]+\.usda\.gov)", expand=False)
    df["subdomain"] = df["subdomain"].fillna("usda.gov (other)")

    # File type from linkUrl
    df["file_ext"] = df["linkUrl"].astype(str).str.extract(r"\.([A-Za-z0-9]{2,5})(?:\?|$)", expand=False).str.lower()
    df["file_ext"] = df["file_ext"].fillna("(none)")

    summary = (df.groupby("subdomain")["total_events"]
                 .agg(downloads="sum", files="count")
                 .sort_values("downloads", ascending=False))
    summary.to_csv(PROC / "system_top_subdomains.csv")
    print(summary.head(15))

    # Chart 1 — top subdomains by downloads
    top = summary.head(12)[::-1]
    fig, ax = plt.subplots(figsize=(8.0, 4.6))
    ax.barh(top.index, top["downloads"], color=NAVY)
    ax.set_title("Top USDA Subdomains by File Downloads (Last 30 Days)")
    ax.set_xlabel("Total downloads")
    save(fig, "A1_top_subdomains")

    # Chart 2 — file-type mix
    by_ext = df.groupby("file_ext")["total_events"].sum().sort_values(ascending=False).head(8)[::-1]
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ax.barh(by_ext.index, by_ext.values, color=BLUE)
    ax.set_title("System-wide Downloads by File Type")
    ax.set_xlabel("Total downloads")
    save(fig, "A2_file_types")

    # Chart 3 — top 10 individual files
    top_files = (df.assign(short=df["page_title"].str.slice(0, 70))
                   .nlargest(10, "total_events")[::-1])
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.barh(top_files["short"], top_files["total_events"], color=NAVY)
    ax.set_title("Top 10 Most-Downloaded USDA Files (Last 30 Days)")
    ax.set_xlabel("Total downloads")
    save(fig, "A3_top_files")


# ---------------------------------------------------------------------------
# Part B — Rural Development (synthetic, calibrated)
# ---------------------------------------------------------------------------
def rural_dev() -> None:
    print("\n[B] Rural Development EDA")
    df = pd.read_csv(PROC / "rd_pages_clean.csv", parse_dates=["month"])

    # Aggregate to page level (across months & devices) for top-N charts
    page_agg = (df.groupby(["program_area", "page_title", "page_path", "page_type"])
                  .agg(sessions=("sessions", "sum"),
                       page_views=("page_views", "sum"),
                       returning_users=("returning_users", "sum"),
                       exits=("exits", "sum"),
                       avg_dur=("avg_session_duration_s",
                                lambda s: np.average(s, weights=df.loc[s.index, "sessions"])),
                       bounce=("bounce_rate",
                               lambda s: np.average(s, weights=df.loc[s.index, "sessions"])),
                       vps=("views_per_session",
                            lambda s: np.average(s, weights=df.loc[s.index, "sessions"])),
                       evps=("events_per_session",
                             lambda s: np.average(s, weights=df.loc[s.index, "sessions"])),
                       ret_ratio=("returning_user_ratio",
                                  lambda s: np.average(s, weights=df.loc[s.index, "sessions"])))
                  .reset_index())
    page_agg["exit_ratio"] = page_agg["exits"] / page_agg["sessions"]
    page_agg.to_csv(PROC / "rd_pages_agg.csv", index=False)

    # B1 — most visited pages
    top10 = page_agg.nlargest(10, "sessions").iloc[::-1]
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    ax.barh(top10["page_title"].str.slice(0, 60), top10["sessions"], color=NAVY)
    ax.set_title("Most Visited USDA Rural Development Pages (Jan 2025 – Jan 2026)")
    ax.set_xlabel("Total sessions")
    save(fig, "B1_top_pages")

    # B2 — Sessions by program area
    by_prog = df.groupby("program_area")["sessions"].sum().sort_values()
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    ax.barh(by_prog.index, by_prog.values, color=BLUE)
    ax.set_title("Sessions by Program Area (Jan 2025 – Jan 2026)")
    ax.set_xlabel("Total sessions")
    save(fig, "B2_program_share")

    # B3 — Monthly seasonality
    by_month = df.groupby("month")["sessions"].sum().reset_index()
    fig, ax = plt.subplots(figsize=(8.6, 4.0))
    ax.plot(by_month["month"], by_month["sessions"], marker="o", color=NAVY, linewidth=2)
    ax.fill_between(by_month["month"], by_month["sessions"], alpha=0.15, color=NAVY)
    ax.set_title("Monthly Traffic — USDA Rural Development")
    ax.set_ylabel("Sessions"); ax.set_xlabel("")
    fig.autofmt_xdate()
    save(fig, "B3_seasonality")

    # B4 — Device split
    by_dev = df.groupby("device_category")["sessions"].sum().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.bar(by_dev.index, by_dev.values, color=[NAVY, BLUE, ACCENT, "#999"])
    ax.set_title("Sessions by Device Category")
    ax.set_ylabel("Total sessions")
    save(fig, "B4_device_split")

    # B5 — Engagement vs Friction scatter (matches midterm slide 15)
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    sizes = np.sqrt(page_agg["sessions"]) * 0.6
    ax.scatter(page_agg["avg_dur"], page_agg["bounce"], s=sizes, alpha=0.55,
               color=BLUE, edgecolor=NAVY, linewidth=0.4)
    ax.set_xlabel("Avg Session Duration (sec, weighted)")
    ax.set_ylabel("Bounce Rate (weighted)")
    ax.set_title("Engagement vs Friction Across Rural Development Pages")
    save(fig, "B5_engagement_friction")

    # B6 — Mobile vs Desktop bounce by program area
    md = (df[df["device_category"].isin(["mobile", "desktop"])]
          .groupby(["program_area", "device_category"])
          .apply(lambda g: np.average(g["bounce_rate"], weights=g["sessions"]))
          .unstack())
    md = md.sort_values("desktop")
    fig, ax = plt.subplots(figsize=(8.6, 5.2))
    x = np.arange(len(md))
    w = 0.4
    ax.barh(x - w/2, md["desktop"], w, label="Desktop", color=NAVY)
    ax.barh(x + w/2, md["mobile"],  w, label="Mobile",  color=WARN)
    ax.set_yticks(x); ax.set_yticklabels(md.index)
    ax.set_xlabel("Bounce Rate")
    ax.set_title("Bounce Rate by Device — Rural Development Programs")
    ax.legend()
    save(fig, "B6_mobile_vs_desktop")

    # B7 — Geographic top states
    us = df[df["country"] == "United States"]
    by_state = us.groupby("state")["sessions"].sum().sort_values(ascending=False).head(15)[::-1]
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    ax.barh(by_state.index, by_state.values, color=NAVY)
    ax.set_title("Top US States by Rural Development Sessions")
    ax.set_xlabel("Sessions")
    save(fig, "B7_top_states")

    print(f"\n  page-level rows: {len(page_agg)}")


def main():
    system_wide()
    rural_dev()
    print("\nEDA complete. Figures in", FIG)


if __name__ == "__main__":
    main()
