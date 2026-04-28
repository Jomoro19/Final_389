"""
04_features.py
--------------
Build engineered features at the page level (aggregated across months and
devices, with mobile/desktop deltas preserved).

Outputs:
    data/processed/rd_features.csv
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
PROC.mkdir(parents=True, exist_ok=True)


def weighted_mean(values, weights):
    return np.average(values, weights=np.maximum(weights, 1))


def main() -> None:
    df = pd.read_csv(PROC / "rd_pages_clean.csv")
    df["month"] = pd.to_datetime(df["month"])

    # ----- Page-level aggregation --------------------------------------------
    g = df.groupby(["program_area", "page_title", "page_path", "page_type"])
    agg = g.apply(lambda x: pd.Series({
        "sessions":              x["sessions"].sum(),
        "page_views":            x["page_views"].sum(),
        "event_count":           x["event_count"].sum(),
        "returning_users":       x["returning_users"].sum(),
        "exits":                 x["exits"].sum(),
        "bounce_rate":           weighted_mean(x["bounce_rate"], x["sessions"]),
        "avg_session_duration_s":weighted_mean(x["avg_session_duration_s"], x["sessions"]),
        "views_per_session":     weighted_mean(x["views_per_session"], x["sessions"]),
        "events_per_session":    weighted_mean(x["events_per_session"], x["sessions"]),
        "returning_user_ratio":  weighted_mean(x["returning_user_ratio"], x["sessions"]),
    })).reset_index()

    agg["exit_ratio"] = agg["exits"] / agg["sessions"].clip(lower=1)

    # ----- Mobile vs Desktop deltas at page level ----------------------------
    md = (df[df["device_category"].isin(["mobile", "desktop"])]
          .groupby(["page_path", "device_category"])
          .apply(lambda x: pd.Series({
              "engagement_proxy": weighted_mean(x["avg_session_duration_s"], x["sessions"]) *
                                  weighted_mean(x["views_per_session"], x["sessions"]),
              "bounce": weighted_mean(x["bounce_rate"], x["sessions"]),
          })).reset_index())
    md_p = md.pivot(index="page_path", columns="device_category",
                    values=["engagement_proxy", "bounce"])
    md_p.columns = [f"{a}_{b}" for a, b in md_p.columns]
    md_p["mobile_desktop_engagement_delta"] = (
        md_p["engagement_proxy_desktop"] - md_p["engagement_proxy_mobile"]
    )
    md_p["mobile_desktop_bounce_delta"] = (
        md_p["bounce_mobile"] - md_p["bounce_desktop"]
    )
    agg = agg.merge(md_p[["mobile_desktop_engagement_delta",
                          "mobile_desktop_bounce_delta"]],
                    left_on="page_path", right_index=True, how="left")

    # ----- Engagement score (0-100) ------------------------------------------
    def minmax(s):
        s = s.astype(float)
        return (s - s.min()) / (s.max() - s.min() + 1e-9)

    eng_components = pd.DataFrame({
        "dur": minmax(agg["avg_session_duration_s"]),
        "vps": minmax(agg["views_per_session"]),
        "evps": minmax(agg["events_per_session"]),
        "ret": minmax(agg["returning_user_ratio"]),
    })
    agg["engagement_score"] = (eng_components.mean(axis=1) * 100).round(1)

    # ----- Friction Index (0-100) --------------------------------------------
    agg["friction_index"] = (
        100 * (0.45 * agg["bounce_rate"]
             + 0.35 * agg["exit_ratio"]
             + 0.20 * (1 - agg["engagement_score"] / 100))
    ).round(1)

    # ----- Service tier heuristic (pre-cluster, used for sanity-checking) ----
    def tier(row):
        if row["friction_index"] < 35 and row["engagement_score"] >= 45:
            return "Well-Served"
        if row["friction_index"] >= 55 or row["engagement_score"] < 25:
            return "Underserved"
        return "Moderately Served"
    agg["heuristic_tier"] = agg.apply(tier, axis=1)

    out = PROC / "rd_features.csv"
    agg.to_csv(out, index=False)
    print(f"Wrote {len(agg)} rows to {out}")
    print(agg[["page_title", "engagement_score", "friction_index", "heuristic_tier"]]
          .sort_values("friction_index", ascending=False).head(10))
    print("\nHeuristic tier counts:")
    print(agg["heuristic_tier"].value_counts())


if __name__ == "__main__":
    main()
