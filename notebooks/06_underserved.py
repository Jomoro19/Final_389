"""
06_underserved.py
-----------------
Underserved analysis + recommendation prioritisation.

For each Rural Development page, compute:
  - friction_index, engagement_score, mobile penalty
  - opportunity_score = sessions × (friction_index / 100)
       (i.e., big traffic × big friction = biggest fix)
  - recommended action archetype + impact / priority labels

Outputs:
    data/processed/opportunities.csv
    data/processed/recommendations.md
    figures/D1_top_opportunities.png
    figures/D2_program_friction_heatmap.png
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
FIG = ROOT / "figures"
NAVY="#0B2545"; BLUE="#1E6091"; WARN="#C44536"; OK="#2A9D8F"; ACCENT="#A3CEF1"
plt.rcParams.update({"font.family":"DejaVu Sans","figure.dpi":130,
                     "savefig.bbox":"tight","savefig.dpi":160,
                     "axes.spines.right":False,"axes.spines.top":False})


def action_for(row) -> str:
    """Map page profile to a concrete recommendation archetype."""
    if row["page_type"] == "application" and row["friction_index"] > 50:
        return "Embed step-by-step application wizard with progress indicator"
    if row["page_type"] == "landing" and row["friction_index"] > 55:
        return "Simplify hero section + add 'Am I eligible?' chatbot entry point"
    if row["page_type"] == "info" and row["bounce_rate"] > 0.65:
        return "Restructure page with FAQ accordions + clearer next-step CTAs"
    if row["page_type"] == "reference" and row["mobile_desktop_bounce_delta"] > 0.10:
        return "Mobile-first redesign of tables + searchable lender directory"
    if row["page_type"] == "contact":
        return "Add state-specific contact resolver + AI deflection for top intents"
    if row["mobile_desktop_engagement_delta"] > row["mobile_desktop_engagement_delta"].mean() if False else row["mobile_desktop_bounce_delta"] > 0.08:
        return "Mobile UX audit (tap targets, font scaling, content prioritisation)"
    return "Add inline guided navigation + AI assistant for top user intents"


def priority_for(row) -> str:
    op = row["opportunity_score"]
    if op > row["op_q75"]:
        return "High"
    if op > row["op_q50"]:
        return "Medium"
    return "Low"


def impact_for(row) -> str:
    if row["service_tier"] == "Underserved" and row["sessions"] > row["sess_q75"]:
        return "High — large reach × poor experience"
    if row["service_tier"] == "Underserved":
        return "Medium — poor experience, smaller reach"
    if row["service_tier"] == "Moderately Served" and row["sessions"] > row["sess_q75"]:
        return "Medium — sizeable reach, moderate friction"
    return "Low — already performing or low traffic"


def main() -> None:
    feat = pd.read_csv(PROC / "rd_features.csv")
    seg = pd.read_csv(PROC / "rd_segments.csv")
    # Dedupe segment assignments on page_path (favor non-Long-Tail rows when both exist)
    seg = (seg.assign(_p=lambda d: (d["service_tier"] == "Long-Tail").astype(int))
              .sort_values("_p")
              .drop_duplicates(subset=["page_path"], keep="first")
              .drop(columns="_p"))
    df = feat.merge(seg[["page_path", "cluster_id", "segment_name", "service_tier"]],
                    on="page_path", how="left")
    df = df.drop_duplicates(subset=["page_path"], keep="first")

    df["opportunity_score"] = (df["sessions"] * df["friction_index"] / 100).round(0)

    # Add quantile columns for vectorised priority/impact assignment
    df["op_q50"] = df["opportunity_score"].quantile(0.50)
    df["op_q75"] = df["opportunity_score"].quantile(0.75)
    df["sess_q75"] = df["sessions"].quantile(0.75)

    df["recommended_action"] = df.apply(action_for, axis=1)
    df["priority"] = df.apply(priority_for, axis=1)
    df["impact"] = df.apply(impact_for, axis=1)

    cols = ["program_area", "page_title", "page_path", "page_type",
            "service_tier", "segment_name",
            "sessions", "bounce_rate", "avg_session_duration_s",
            "engagement_score", "friction_index",
            "mobile_desktop_bounce_delta", "mobile_desktop_engagement_delta",
            "opportunity_score", "recommended_action", "impact", "priority"]
    out = df[cols].sort_values("opportunity_score", ascending=False)
    out.to_csv(PROC / "opportunities.csv", index=False)

    # ----- Markdown recommendations report -----------------------------------
    by_priority = out.groupby("priority").size().to_dict()
    md = ["# Recommendations & Opportunities\n",
          f"- Total pages analysed: {len(out)}",
          f"- High priority: {by_priority.get('High', 0)}",
          f"- Medium priority: {by_priority.get('Medium', 0)}",
          f"- Low priority: {by_priority.get('Low', 0)}\n",
          "## Top 15 Opportunities (by opportunity_score = sessions × friction)\n"]
    for _, r in out.head(15).iterrows():
        md.append(f"### {r['page_title']}  *({r['program_area']})*")
        md.append(f"- Path: `{r['page_path']}`  |  Type: {r['page_type']}")
        md.append(f"- Tier: **{r['service_tier']}**  |  Segment: {r['segment_name']}")
        md.append(f"- Sessions: {int(r['sessions']):,}  |  Bounce: {r['bounce_rate']:.0%}  "
                  f"|  Friction: {r['friction_index']:.0f}/100  |  Engagement: {r['engagement_score']:.0f}/100")
        md.append(f"- Mobile bounce penalty vs desktop: {r['mobile_desktop_bounce_delta']:+.0%}")
        md.append(f"- **Action:** {r['recommended_action']}")
        md.append(f"- Impact: {r['impact']}  |  Priority: **{r['priority']}**\n")

    md.append("## Program-area roll-up\n")
    prog = (out.groupby("program_area")
              .agg(pages=("page_path", "count"),
                   sessions=("sessions", "sum"),
                   avg_friction=("friction_index", "mean"),
                   high_priority=("priority", lambda s: (s == "High").sum()))
              .sort_values("avg_friction", ascending=False))
    md.append(prog.round(1).to_markdown())
    (PROC / "recommendations.md").write_text("\n".join(md))

    # ----- Charts -------------------------------------------------------------
    # D1 - top 12 opportunities
    top = out.head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.0))
    bars = ax.barh(top["page_title"].str.slice(0, 55), top["opportunity_score"],
                   color=[WARN if t == "Underserved" else BLUE
                          for t in top["service_tier"]])
    ax.set_title("Top Opportunity Pages (sessions × friction)")
    ax.set_xlabel("Opportunity score")
    fig.savefig(FIG / "D1_top_opportunities.png", facecolor="white")
    plt.close(fig)

    # D2 - program × tier heatmap of friction
    pivot = (out.groupby(["program_area", "service_tier"])["friction_index"]
                .mean().unstack().round(0))
    pivot = pivot[["Well-Served", "Moderately Served", "Underserved"]] if "Well-Served" in pivot.columns else pivot
    fig, ax = plt.subplots(figsize=(8.6, 5.6))
    im = ax.imshow(pivot.fillna(0).values, cmap="RdYlGn_r", aspect="auto", vmin=20, vmax=70)
    ax.set_xticks(range(len(pivot.columns))); ax.set_xticklabels(pivot.columns)
    ax.set_yticks(range(len(pivot.index))); ax.set_yticklabels(pivot.index)
    for i in range(len(pivot.index)):
        for j in range(len(pivot.columns)):
            v = pivot.iloc[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{int(v)}", ha="center", va="center",
                        color="white" if v > 45 else NAVY, fontsize=10, fontweight="bold")
    ax.set_title("Avg Friction Index by Program × Service Tier")
    fig.colorbar(im, ax=ax, label="Friction Index")
    fig.savefig(FIG / "D2_program_friction_heatmap.png", facecolor="white")
    plt.close(fig)

    # D3 - mobile penalty distribution
    fig, ax = plt.subplots(figsize=(8.0, 4.0))
    ax.hist(df["mobile_desktop_bounce_delta"].dropna(), bins=20, color=BLUE, edgecolor="white")
    ax.axvline(0, color=NAVY, linestyle="--", linewidth=1)
    ax.set_title("Mobile Bounce Penalty (Mobile − Desktop) — distribution across pages")
    ax.set_xlabel("Bounce-rate delta")
    ax.set_ylabel("Pages")
    fig.savefig(FIG / "D3_mobile_penalty.png", facecolor="white")
    plt.close(fig)

    print(f"Wrote {len(out)} opportunities. High={by_priority.get('High',0)}, "
          f"Med={by_priority.get('Medium',0)}, Low={by_priority.get('Low',0)}")


if __name__ == "__main__":
    main()
