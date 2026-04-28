"""
05_clustering.py
----------------
Cluster Rural Development pages on engagement & friction features.
Uses K-Means with K selected by silhouette + elbow.
Compares with hierarchical clustering as robustness check.

Outputs:
    data/processed/rd_segments.csv
    data/processed/cluster_summary.md
    figures/C1_elbow_silhouette.png
    figures/C2_segment_radar.png
    figures/C3_segment_traffic.png
"""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import silhouette_score, davies_bouldin_score
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
FIG = ROOT / "figures"

NAVY = "#0B2545"; BLUE = "#1E6091"; ACCENT = "#A3CEF1"; WARN = "#C44536"; OK = "#2A9D8F"
plt.rcParams.update({"font.family":"DejaVu Sans","figure.dpi":130,
                     "savefig.bbox":"tight","savefig.dpi":160,
                     "axes.spines.right":False,"axes.spines.top":False})

CLUSTER_FEATURES = [
    "sessions",
    "bounce_rate",
    "avg_session_duration_s",
    "views_per_session",
    "returning_user_ratio",
    "events_per_session",
    "exit_ratio",
]


def main() -> None:
    df_all = pd.read_csv(PROC / "rd_features.csv")

    # Filter to pages with meaningful traffic for clustering.
    # Long-tail pages (< 500 sessions in 13 months) get bucketed separately.
    MIN_SESSIONS_FOR_CLUSTER = 500
    cluster_mask = df_all["sessions"] >= MIN_SESSIONS_FOR_CLUSTER
    df = df_all[cluster_mask].reset_index(drop=True).copy()
    long_tail = df_all[~cluster_mask].reset_index(drop=True).copy()
    print(f"Clustering on {len(df)} pages (≥ {MIN_SESSIONS_FOR_CLUSTER} sessions); "
          f"{len(long_tail)} long-tail pages held aside.")

    X = df[CLUSTER_FEATURES].copy()

    # log-scale sessions to dampen heavy tail before standardisation
    X["sessions"] = np.log1p(X["sessions"])

    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)

    # --- K sweep ---------------------------------------------------------------
    ks = list(range(2, 9))
    inertias, sils, dbs = [], [], []
    for k in ks:
        km = KMeans(n_clusters=k, n_init=20, random_state=42).fit(Xs)
        inertias.append(km.inertia_)
        sils.append(silhouette_score(Xs, km.labels_))
        dbs.append(davies_bouldin_score(Xs, km.labels_))

    fig, ax1 = plt.subplots(figsize=(8, 4.2))
    ax1.plot(ks, inertias, marker="o", color=NAVY, label="Inertia (elbow)")
    ax1.set_xlabel("K"); ax1.set_ylabel("Inertia", color=NAVY)
    ax2 = ax1.twinx()
    ax2.plot(ks, sils, marker="s", color=WARN, label="Silhouette")
    ax2.set_ylabel("Silhouette", color=WARN)
    ax1.set_title("K-Selection: Elbow & Silhouette")
    fig.tight_layout()
    fig.savefig(FIG / "C1_elbow_silhouette.png", facecolor="white")
    plt.close(fig)

    # Pick K = best silhouette in [3,5] (interpretability sweet spot)
    cand = [(k, s) for k, s in zip(ks, sils) if 3 <= k <= 5]
    K = max(cand, key=lambda t: t[1])[0]
    print(f"Selected K = {K} (silhouette = {dict(zip(ks,sils))[K]:.3f})")

    final_km = KMeans(n_clusters=K, n_init=50, random_state=42).fit(Xs)
    df["cluster_id"] = final_km.labels_

    # --- Compare with hierarchical (robustness) -------------------------------
    agglo = AgglomerativeClustering(n_clusters=K).fit(Xs)
    overlap = (
        pd.crosstab(df["cluster_id"], agglo.labels_, normalize="index").max(axis=1).mean()
    )
    print(f"Mean K-Means↔Hierarchical row overlap: {overlap:.2f}")

    # --- Profile clusters -----------------------------------------------------
    profile_cols = ["sessions", "bounce_rate", "avg_session_duration_s",
                    "views_per_session", "returning_user_ratio",
                    "events_per_session", "exit_ratio",
                    "engagement_score", "friction_index"]
    profile = df.groupby("cluster_id")[profile_cols].mean().round(2)
    profile["n_pages"] = df["cluster_id"].value_counts().sort_index()
    profile["sessions_total"] = df.groupby("cluster_id")["sessions"].sum()
    profile = profile.sort_values("friction_index")

    # --- Assign business names ------------------------------------------------
    name_map, tier_map = {}, {}
    sorted_ids = list(profile.index)
    for rank, cid in enumerate(sorted_ids):
        row = profile.loc[cid]
        eng = row["engagement_score"]; fric = row["friction_index"]
        ret = row["returning_user_ratio"]; sess = row["sessions"]
        ptypes = df[df["cluster_id"] == cid]["page_type"].mode().iloc[0]

        if rank == 0:
            name = "Power Users Hub" if ret > 0.30 else "Well-Served Reference"
            tier = "Well-Served"
        elif rank == len(sorted_ids) - 1:
            name = "High-Friction Landing"
            tier = "Underserved"
        else:
            # Disambiguate the middle clusters by their distinguishing features
            if ret > 0.40:
                name = "Returning-Visitor Page"
                tier = "Moderately Served"
            elif sess > df["sessions"].median() and ptypes in ("hub", "landing"):
                name = "High-Demand Program Page"
                tier = "Moderately Served"
            elif eng < 35 and row["views_per_session"] < 1.4:
                name = "Quick-Look Info Page"
                tier = "Underserved" if fric > 55 else "Moderately Served"
            else:
                name = "Engaged Mid-Tier Content"
                tier = "Moderately Served"
        name_map[cid] = name
        tier_map[cid] = tier

    # Ensure uniqueness — if any name collides, add a numeric suffix
    seen = {}
    for cid, name in list(name_map.items()):
        if name in seen.values():
            # Distinguish by traffic rank
            sess_total = profile.loc[cid, "sessions_total"]
            other_cid = next(c for c, n in seen.items() if n == name)
            other_sess = profile.loc[other_cid, "sessions_total"]
            if sess_total > other_sess:
                name_map[cid] = f"{name} (High Traffic)"
                name_map[other_cid] = f"{name} (Low Traffic)"
            else:
                name_map[cid] = f"{name} (Low Traffic)"
                name_map[other_cid] = f"{name} (High Traffic)"
        seen[cid] = name_map[cid]

    df["segment_name"] = df["cluster_id"].map(name_map)
    df["service_tier"] = df["cluster_id"].map(tier_map)
    profile["segment_name"] = profile.index.map(name_map)
    profile["service_tier"] = profile.index.map(tier_map)

    # Add long-tail back as a separate "Long-Tail" segment (not clustered)
    if len(long_tail):
        long_tail["cluster_id"] = -1
        long_tail["segment_name"] = "Long-Tail Pages"
        long_tail["service_tier"] = "Long-Tail"
    combined = pd.concat([df, long_tail], ignore_index=True)
    combined.to_csv(PROC / "rd_segments.csv", index=False)
    profile.to_csv(PROC / "cluster_profile.csv")

    # Summary markdown
    md = ["# Cluster Profile Summary\n",
          f"K = {K}, KMeans↔Hierarchical row overlap = {overlap:.2f}\n"]
    for cid in sorted_ids:
        row = profile.loc[cid]
        md.append(f"## Cluster {cid} — {row['segment_name']} ({row['service_tier']})")
        md.append(f"- Pages: {int(row['n_pages'])}  |  Total sessions: {int(row['sessions_total']):,}")
        md.append(f"- Avg bounce: {row['bounce_rate']:.2f}  |  Avg duration: {row['avg_session_duration_s']:.0f}s")
        md.append(f"- Views/session: {row['views_per_session']:.2f}  |  Returning ratio: {row['returning_user_ratio']:.2f}")
        md.append(f"- Engagement score: {row['engagement_score']:.1f}/100  |  Friction index: {row['friction_index']:.1f}/100")
        md.append("")
    (PROC / "cluster_summary.md").write_text("\n".join(md))

    # --- Charts ---------------------------------------------------------------
    # C2 - radar of mean profile by segment (normalised 0-1)
    radar_cols = ["bounce_rate", "avg_session_duration_s", "views_per_session",
                  "returning_user_ratio", "events_per_session"]
    norm = profile[radar_cols].copy()
    for c in radar_cols:
        norm[c] = (norm[c] - norm[c].min()) / (norm[c].max() - norm[c].min() + 1e-9)

    angles = np.linspace(0, 2*np.pi, len(radar_cols), endpoint=False).tolist()
    angles += angles[:1]
    fig, ax = plt.subplots(figsize=(7, 6.4), subplot_kw={"projection":"polar"})
    palette = [OK, BLUE, NAVY, "#7B2CBF", WARN]
    for i, cid in enumerate(profile.index):
        vals = norm.loc[cid].tolist() + [norm.loc[cid].iloc[0]]
        color = palette[i % len(palette)]
        ax.plot(angles, vals, color=color, linewidth=2,
                label=f"{profile.loc[cid,'segment_name']}")
        ax.fill(angles, vals, color=color, alpha=0.10)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(["Bounce", "Duration", "Views/Sess", "Returning", "Events/Sess"])
    ax.set_yticks([])
    ax.set_title("Segment Profile Radar (normalised)", pad=18)
    ax.legend(loc="upper right", bbox_to_anchor=(1.45, 1.05), fontsize=9)
    fig.savefig(FIG / "C2_segment_radar.png", facecolor="white")
    plt.close(fig)

    # C3 - traffic per segment, coloured by tier
    tier_color = {"Well-Served": OK, "Moderately Served": BLUE, "Underserved": WARN}
    seg_traffic = profile[["sessions_total", "n_pages", "service_tier", "segment_name"]].copy()
    seg_traffic = seg_traffic.sort_values("sessions_total", ascending=True)
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    ax.barh(seg_traffic["segment_name"], seg_traffic["sessions_total"],
            color=[tier_color[t] for t in seg_traffic["service_tier"]])
    for i, (n, st) in enumerate(zip(seg_traffic["n_pages"], seg_traffic["service_tier"])):
        ax.text(seg_traffic["sessions_total"].iloc[i], i,
                f"  {int(n)} pages · {st}", va="center", fontsize=9)
    ax.set_xlabel("Total sessions")
    ax.set_title("Sessions by RD Segment (Jan 2025 – Jan 2026)")
    fig.savefig(FIG / "C3_segment_traffic.png", facecolor="white")
    plt.close(fig)

    # C4 - friction vs engagement, coloured by segment
    fig, ax = plt.subplots(figsize=(8.6, 5.0))
    for cid in profile.index:
        sub = df[df["cluster_id"] == cid]
        ax.scatter(sub["engagement_score"], sub["friction_index"],
                   s=np.sqrt(sub["sessions"]) * 0.45, alpha=0.7,
                   color=palette[list(profile.index).index(cid) % len(palette)],
                   label=name_map[cid])
    ax.set_xlabel("Engagement Score (0–100)")
    ax.set_ylabel("Friction Index (0–100)")
    ax.set_title("Page Segments — Engagement vs Friction")
    ax.legend(loc="upper right", fontsize=9)
    fig.savefig(FIG / "C4_segment_scatter.png", facecolor="white")
    plt.close(fig)

    print("\nSegment counts:")
    print(df.groupby(["service_tier", "segment_name"]).size())


if __name__ == "__main__":
    main()
