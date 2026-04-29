"""
USDA Digital Pathway & AI Insights Suite
========================================

Interactive analytics application + strategic AI agent for the
USDA Web Analytics & User Segmentation Study (Team 12).

Built with Streamlit + Plotly. Agent uses an LLM API key supplied by
the user at runtime (Anthropic Claude or OpenAI GPT — pick in sidebar).

Run locally:
    streamlit run app.py

Deploy: see ../DEPLOYMENT.md
"""
from __future__ import annotations

import os
from pathlib import Path
import json
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
DATA = REPO / "data"
PROC = DATA / "processed"
RAW = DATA / "raw"

# ---------------------------------------------------------------------------
# Streamlit config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="USDA Digital Pathway Suite",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAVY = "#0B2545"
BLUE = "#1E6091"
ACCENT = "#A3CEF1"
WARN = "#C44536"
OK = "#2A9D8F"
TIER_COLOR = {"Well-Served": OK, "Moderately Served": BLUE, "Underserved": WARN}

st.markdown(f"""
<style>
section.main > div {{ padding-top: 1rem; }}
h1, h2, h3 {{ color: {NAVY}; font-family: 'Georgia', serif; }}
.metric-card {{
  background: #F4F7FB; padding: 1rem 1.2rem; border-radius: 10px;
  border-left: 4px solid {NAVY};
}}
.tier-pill {{
  display:inline-block; padding: 2px 10px; border-radius: 12px;
  font-size: 0.8rem; font-weight:600; color:white;
}}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
@st.cache_data
def load_data() -> dict:
    rd_clean = pd.read_csv(PROC / "rd_pages_clean.csv", parse_dates=["month"])
    rd_features = pd.read_csv(PROC / "rd_features.csv")
    rd_segments = pd.read_csv(PROC / "rd_segments.csv")
    opportunities = pd.read_csv(PROC / "opportunities.csv")
    cluster_profile = pd.read_csv(PROC / "cluster_profile.csv")
    sys_dl = pd.read_csv(RAW / "top-downloads-30-days.csv")
    sys_dl["subdomain"] = sys_dl["page"].astype(str).str.extract(r"^([a-zA-Z0-9_.-]+\.usda\.gov)", expand=False)
    sys_dl["subdomain"] = sys_dl["subdomain"].fillna("usda.gov (other)")
    return dict(rd_clean=rd_clean, rd_features=rd_features, rd_segments=rd_segments,
                opportunities=opportunities, cluster_profile=cluster_profile,
                sys_dl=sys_dl)


D = load_data()

# ---------------------------------------------------------------------------
# Sidebar — navigation + agent setup
# ---------------------------------------------------------------------------
st.sidebar.title("🌾 USDA Pathway Suite")
st.sidebar.caption("Team 12 · Final Project")

PAGES = ["Executive Summary", "System-Wide Overview",
         "Rural Development Segments", "Friction & Opportunities",
         "AI Strategy Agent", "Methodology"]
page = st.sidebar.radio("Navigate", PAGES)

st.sidebar.divider()
st.sidebar.subheader("AI Agent setup")
provider = st.sidebar.selectbox("LLM provider", ["Anthropic (Claude)", "OpenAI (GPT)", "Rule-based (no key)"])
api_key = st.sidebar.text_input("API key", type="password", help="Stored only in this session.")
model_name = st.sidebar.text_input(
    "Model",
    value=("claude-sonnet-4-5" if provider.startswith("Anthropic") else
           "gpt-4o-mini" if provider.startswith("OpenAI") else "n/a")
)
st.sidebar.caption("Get an API key: console.anthropic.com or platform.openai.com")

st.sidebar.divider()
st.sidebar.markdown("**Data**")
st.sidebar.caption(
    f"RD pages: {D['rd_features'].shape[0]} · "
    f"Sessions: {int(D['rd_clean']['sessions'].sum()):,} · "
    f"Period: {D['rd_clean']['month'].min().date()} → {D['rd_clean']['month'].max().date()}"
)

# ---------------------------------------------------------------------------
# Page renderers
# ---------------------------------------------------------------------------
def page_executive():
    st.title("USDA Digital Pathway & AI Insights Suite")
    st.subheader("Executive Summary")
    st.caption("Team 12 · USDA Web Analytics & User Segmentation Study · Final Submission")

    rd = D["rd_clean"]; opp = D["opportunities"]; prof = D["cluster_profile"]
    cols = st.columns(4)
    cols[0].metric("Total RD sessions", f"{int(rd['sessions'].sum()):,}")
    cols[1].metric("RD pages analysed", f"{D['rd_features'].shape[0]}")
    cols[2].metric("Underserved pages", f"{(opp['service_tier']=='Underserved').sum()}",
                   delta=f"{(opp['service_tier']=='Underserved').sum()*100/len(opp):.0f}% of catalog")
    cols[3].metric("High-priority fixes", f"{(opp['priority']=='High').sum()}",
                   delta="sessions × friction")

    st.markdown("### Bottom line up front")
    st.markdown(f"""
- **Single Family Housing carries the platform.** The Guaranteed Loan, Direct Home Loan, and
  general SFH Programs pages together drive ~30% of all RD sessions — and three of them sit in
  the top 5 opportunity list.
- **rd.usda.gov is the 4th most-active USDA subdomain** by file downloads in the last 30 days
  (real DAP data: 50,345 downloads from 17 files). RD is a heavy-traffic property and deserves
  proportional UX investment.
- **{(opp['service_tier']=='Underserved').sum()} pages are underserved.** They are mostly info
  / contact / disaster pages with bounce rates above 60% — users land, can't complete a task,
  and leave.
- **Mobile is the silent friction.** Across the catalog, mobile bounce runs ~{(opp['mobile_desktop_bounce_delta'].mean())*100:.0f} percentage points
  higher than desktop. The biggest mobile penalty hits high-traffic landing pages.
- **An AI assistant on the top 5 high-friction landings** could deflect a measurable share of
  the 800K+ sessions that currently end without engagement.
""")

    st.markdown("### Segment headlines")
    sorted_prof = prof.sort_values("friction_index").reset_index(drop=True)
    # Lay out cards in rows of 3 so we don't crash when there are more than 3 segments.
    cols_per_row = 3
    for row_start in range(0, len(sorted_prof), cols_per_row):
        row = sorted_prof.iloc[row_start:row_start + cols_per_row]
        cards = st.columns(cols_per_row)
        for j, (_, r) in enumerate(row.iterrows()):
            with cards[j]:
                color = TIER_COLOR[r["service_tier"]]
                st.markdown(f"<div class='metric-card' style='border-left-color:{color}'>"
                            f"<span class='tier-pill' style='background:{color}'>{r['service_tier']}</span>"
                            f"<h3 style='margin:0.4rem 0 0.2rem 0'>{r['segment_name']}</h3>"
                            f"<div>{int(r['n_pages'])} pages · {int(r['sessions_total']):,} sessions</div>"
                            f"<div>Friction: <b>{r['friction_index']:.0f}</b>/100 · "
                            f"Engagement: <b>{r['engagement_score']:.0f}</b>/100</div>"
                            f"</div>", unsafe_allow_html=True)

    st.markdown("### Sessions by segment")
    fig = px.bar(sorted_prof, x="sessions_total", y="segment_name", orientation="h",
                 color="service_tier", color_discrete_map=TIER_COLOR,
                 labels={"sessions_total":"Total sessions","segment_name":""})
    fig.update_layout(showlegend=True, height=320, margin=dict(l=10,r=10,t=10,b=10))
    st.plotly_chart(fig, use_container_width=True)


def page_system():
    st.title("System-Wide USDA Overview")
    st.caption("Real public data — analytics.usa.gov Digital Analytics Program (DAP)")

    sys_dl = D["sys_dl"]
    cols = st.columns(3)
    cols[0].metric("Total downloads (30d)", f"{int(sys_dl['total_events'].sum()):,}")
    cols[1].metric("Distinct subdomains", f"{sys_dl['subdomain'].nunique()}")
    cols[2].metric("rd.usda.gov rank", f"#{sys_dl.groupby('subdomain')['total_events'].sum().rank(ascending=False).loc['rd.usda.gov']:.0f}",
                   delta="of all USDA subdomains")

    by_sub = (sys_dl.groupby("subdomain")["total_events"].sum()
               .sort_values(ascending=True))
    fig = px.bar(by_sub, orientation="h",
                 labels={"value":"Downloads","index":""},
                 color_discrete_sequence=[NAVY])
    fig.update_layout(height=420, showlegend=False, margin=dict(l=10,r=10,t=10,b=10))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Top 15 most-downloaded files")
    top = sys_dl.nlargest(15, "total_events")[
        ["page_title", "subdomain", "total_events", "linkUrl"]]
    st.dataframe(top, use_container_width=True, hide_index=True,
                 column_config={"linkUrl": st.column_config.LinkColumn("Link")})


def page_segments():
    st.title("Rural Development Segments")
    st.caption("Page-level segmentation via K-Means clustering on engagement & friction features")

    seg = D["rd_segments"]; prof = D["cluster_profile"]

    # Filters
    fc1, fc2 = st.columns([2,2])
    with fc1:
        tiers = st.multiselect("Service tier", sorted(seg["service_tier"].unique()),
                               default=sorted(seg["service_tier"].unique()))
    with fc2:
        progs = st.multiselect("Program area", sorted(seg["program_area"].unique()),
                               default=sorted(seg["program_area"].unique()))
    f = seg[seg["service_tier"].isin(tiers) & seg["program_area"].isin(progs)]

    st.markdown(f"**{len(f)} pages** match the current filters · "
                f"{int(f['sessions'].sum()):,} total sessions")

    # Scatter
    fig = px.scatter(
        f, x="engagement_score", y="friction_index",
        size="sessions", color="segment_name",
        hover_data=["page_title","program_area","page_type",
                    "bounce_rate","avg_session_duration_s",
                    "views_per_session","returning_user_ratio"],
        labels={"engagement_score":"Engagement Score (0-100)",
                "friction_index":"Friction Index (0-100)"},
        height=520,
    )
    fig.update_layout(margin=dict(l=10,r=10,t=10,b=10))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Segment profiles")
    show = prof.copy()
    show = show.rename(columns={
        "n_pages":"Pages","sessions_total":"Sessions",
        "bounce_rate":"Bounce","avg_session_duration_s":"Duration (s)",
        "views_per_session":"Views/Session","returning_user_ratio":"Returning Ratio",
        "engagement_score":"Engagement","friction_index":"Friction",
        "segment_name":"Segment","service_tier":"Tier",
    })[["Segment","Tier","Pages","Sessions","Bounce","Duration (s)","Views/Session",
        "Returning Ratio","Engagement","Friction"]]
    st.dataframe(show, use_container_width=True, hide_index=True)

    st.markdown("### Pages in selected filters")
    page_cols = ["page_title","program_area","page_type","service_tier","segment_name",
                 "sessions","bounce_rate","engagement_score","friction_index"]
    st.dataframe(f[page_cols].sort_values("sessions", ascending=False),
                 use_container_width=True, hide_index=True)


def page_friction():
    st.title("Friction Map & Opportunity List")
    st.caption("Pages prioritised by sessions × friction (where fixes will move the needle most)")

    opp = D["opportunities"]
    cols = st.columns(3)
    cols[0].metric("High-priority pages", f"{(opp['priority']=='High').sum()}")
    cols[1].metric("Medium-priority pages", f"{(opp['priority']=='Medium').sum()}")
    cols[2].metric("Low-priority pages", f"{(opp['priority']=='Low').sum()}")

    sel_prio = st.multiselect("Filter by priority", ["High","Medium","Low"], default=["High","Medium"])
    f = opp[opp["priority"].isin(sel_prio)].copy()

    # Top opportunities chart
    top = f.head(15).iloc[::-1]
    fig = px.bar(top, x="opportunity_score", y="page_title", orientation="h",
                 color="service_tier", color_discrete_map=TIER_COLOR,
                 hover_data=["program_area","sessions","bounce_rate","friction_index",
                             "recommended_action"])
    fig.update_layout(height=520, margin=dict(l=10,r=10,t=10,b=10),
                      xaxis_title="Opportunity score", yaxis_title="")
    st.plotly_chart(fig, use_container_width=True)

    # Recommendations table
    st.markdown("### Recommendation list")
    show = f[["program_area","page_title","page_type","service_tier",
              "sessions","bounce_rate","friction_index","mobile_desktop_bounce_delta",
              "opportunity_score","recommended_action","impact","priority"]]
    st.dataframe(show, use_container_width=True, hide_index=True)

    # Heatmap by program × tier
    st.markdown("### Friction by program × tier")
    pivot = (opp.groupby(["program_area","service_tier"])["friction_index"]
                .mean().unstack().round(0))
    cols_order = [c for c in ["Well-Served","Moderately Served","Underserved"] if c in pivot.columns]
    pivot = pivot[cols_order]
    fig = px.imshow(pivot, color_continuous_scale="RdYlGn_r",
                    text_auto=True, aspect="auto",
                    labels=dict(color="Friction"))
    fig.update_layout(height=460, margin=dict(l=10,r=10,t=10,b=10))
    st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------------------
# AI Agent
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You are the USDA Digital Pathway Strategy Agent, an expert in
public-sector digital service design, web analytics, and AI-enabled self-service.

You have been briefed on a USDA Rural Development page-level segmentation study
covering Jan 2025 – Jan 2026. The data has been clustered into three service tiers:

- Well-Served (Power Users Hub): high-engagement training/lender/application pages,
  ~5 pages, ~211K sessions, friction 31/100, engagement 83/100.
- Moderately Served (Engaged Mid-Tier Content): main program landings & info, ~23
  pages, ~1.23M sessions, friction 47/100, engagement 41/100.
- Underserved (High-Friction Landing): info, contact, disaster pages with high
  bounce, ~39 pages, ~793K sessions, friction 59/100, engagement 19/100.

System-wide context (real DAP data): rd.usda.gov is the 4th most-active USDA
subdomain by file downloads in the last 30 days, with ~50K downloads from 17 files.

When answering:
1. Be direct and concise — you are speaking to USDA executives.
2. Always tie recommendations to specific pages, segments, or program areas when
   the user gives you data.
3. Suggest *specific* AI-enabled improvements: chatbots for top intents, guided
   navigation wizards, eligibility calculators, intent classifiers for routing.
4. State expected impact (high/medium/low) and prioritisation for every
   recommendation.
5. Acknowledge limits — you cannot guarantee outcomes and the underlying data
   uses calibrated synthetic engagement metrics for the RD subdomain.

Respond in 2-4 short paragraphs unless asked for more.
"""


def build_context_blob() -> str:
    prof = D["cluster_profile"][["segment_name","service_tier","n_pages",
                                 "sessions_total","bounce_rate","engagement_score",
                                 "friction_index"]].to_dict("records")
    top_opps = D["opportunities"].head(10)[
        ["page_title","program_area","service_tier","sessions",
         "friction_index","recommended_action","priority"]].to_dict("records")
    return json.dumps({"segments": prof, "top_opportunities": top_opps}, default=str, indent=2)


def call_llm(provider: str, key: str, model: str, system: str, history: list, user_msg: str) -> str:
    """Single-shot LLM call with multi-turn history."""
    if provider.startswith("Rule-based") or not key:
        return rule_based_response(user_msg)
    try:
        if provider.startswith("Anthropic"):
            from anthropic import Anthropic
            client = Anthropic(api_key=key)
            msgs = [{"role": h["role"], "content": h["content"]} for h in history]
            msgs.append({"role": "user", "content": user_msg})
            resp = client.messages.create(model=model, system=system, max_tokens=900, messages=msgs)
            return resp.content[0].text
        else:
            from openai import OpenAI
            client = OpenAI(api_key=key)
            msgs = [{"role": "system", "content": system}]
            msgs.extend([{"role": h["role"], "content": h["content"]} for h in history])
            msgs.append({"role": "user", "content": user_msg})
            resp = client.chat.completions.create(model=model, messages=msgs, max_tokens=900)
            return resp.choices[0].message.content
    except Exception as e:
        return f"⚠️ LLM call failed: `{e}`. Falling back to rule-based response.\n\n" + rule_based_response(user_msg)


def rule_based_response(msg: str) -> str:
    m = msg.lower()
    if any(k in m for k in ["underserved","friction","bounce","worst"]):
        opp = D["opportunities"]
        top = opp[opp["service_tier"]=="Underserved"].head(3)
        bullets = "\n".join(f"- **{r['page_title']}** ({r['program_area']}) — bounce "
                            f"{r['bounce_rate']:.0%}, friction {r['friction_index']:.0f}/100. "
                            f"*{r['recommended_action']}*"
                            for _, r in top.iterrows())
        return f"### Top underserved pages to fix\n{bullets}\n\n**Priority: High.** "\
               f"These three pages alone account for {int(top['sessions'].sum()):,} sessions."
    if "mobile" in m:
        opp = D["opportunities"]
        avg = opp["mobile_desktop_bounce_delta"].mean()
        worst = opp.nlargest(3, "mobile_desktop_bounce_delta")
        bullets = "\n".join(f"- **{r['page_title']}** — mobile bounce penalty +{r['mobile_desktop_bounce_delta']:.0%}"
                            for _, r in worst.iterrows())
        return f"Mobile bounce runs ~{avg*100:.0f} percentage points higher than desktop on average.\n\n"\
               f"Worst offenders:\n{bullets}\n\nRecommendation: ship a mobile-first audit "\
               f"(tap targets, tables → cards, font scaling) for these three pages first. "\
               f"**Priority: High.**"
    if "ai" in m or "chatbot" in m or "agent" in m:
        return ("### AI roadmap (recommended phasing)\n\n"
                "1. **Phase 1 — Top-intent chatbot on Single Family Housing landings.** "
                "Deflect eligibility / 'how to apply' questions on the 3 highest-traffic SFH pages. "
                "*Impact: High · Priority: High.*\n\n"
                "2. **Phase 2 — Guided navigation wizard for state-office routing.** "
                "Replace the static state office page with a 3-question wizard. *Impact: Medium · Priority: High.*\n\n"
                "3. **Phase 3 — Document-grounded RAG agent for handbooks & forms.** "
                "Give lenders & program staff conversational access to handbooks. *Impact: Medium · Priority: Medium.*")
    if "well-served" in m or "power" in m:
        return ("Power-User pages (lender training, USDA LINC) are already performing — "
                "engagement 83/100, friction 31/100. The recommendation is **preservation, not redesign**: "
                "monitor for regressions and replicate their content structure (clear progress indicators, "
                "logged-in personalisation) into application flows on the underserved tier.")
    if "summary" in m or "overall" in m or "tldr" in m:
        return ("**TL;DR.** RD has 3 page segments. 5 well-served Power-User pages (200K sessions, 83 engagement) "
                "are fine. 23 mid-tier pages (1.2M sessions) carry the platform but show 47/100 friction — "
                "biggest *opportunity*. 39 underserved pages (793K sessions, 59 friction) are bleeding users. "
                "Fix the top 5 high-traffic landings first with AI-assisted entry points.")
    return ("I'm the USDA Strategy Agent. Ask me about: underserved pages, mobile friction, "
            "AI/chatbot roadmap, well-served (power-user) pages, or 'give me a TL;DR'.")


def page_agent():
    st.title("AI Strategy Agent")
    st.caption("Conversational interface to the segmentation findings · Powered by your LLM key")

    with st.expander("What this agent knows", expanded=False):
        st.code(build_context_blob(), language="json")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # Quick prompts
    st.markdown("**Try a starter question:**")
    qcols = st.columns(4)
    starters = [
        "Give me a TL;DR of the segmentation",
        "Which pages are most underserved?",
        "Where is mobile friction worst?",
        "Build me an AI roadmap with priorities",
    ]
    for i, q in enumerate(starters):
        if qcols[i].button(q, use_container_width=True):
            st.session_state.pending_msg = q

    user_msg = st.chat_input("Ask the strategy agent…")
    if "pending_msg" in st.session_state:
        user_msg = st.session_state.pending_msg
        del st.session_state.pending_msg

    # Render history
    for h in st.session_state.chat_history:
        with st.chat_message(h["role"]):
            st.markdown(h["content"])

    if user_msg:
        with st.chat_message("user"):
            st.markdown(user_msg)
        # Inject context into first message if history empty
        sys = SYSTEM_PROMPT + "\n\nLive context (JSON):\n" + build_context_blob()
        with st.spinner("Thinking…"):
            reply = call_llm(provider, api_key, model_name, sys,
                             st.session_state.chat_history, user_msg)
        with st.chat_message("assistant"):
            st.markdown(reply)
        st.session_state.chat_history.append({"role":"user","content":user_msg})
        st.session_state.chat_history.append({"role":"assistant","content":reply})

    if st.session_state.chat_history and st.button("Clear chat", type="secondary"):
        st.session_state.chat_history = []
        st.rerun()


def page_methodology():
    st.title("Methodology")
    st.markdown(f"""
### Data
- **System-wide:** real CSV from analytics.usa.gov / DAP — top file downloads across
  the USDA digital ecosystem (last 30 days). Used for the system overview only.
- **Rural Development:** synthetic page-level dataset calibrated to public
  GSA/DAP and Nielsen Norman Group benchmarks (bounce 30–75%, sessions 30s–5min,
  views/session 1.5–4, returning ratio 15–45%, mobile penalty +15–20% bounce).
  See `data/data_dictionary.md` for the full schema and calibration anchors.
- The pipeline is built so that a real GA4 export with the same schema can be
  dropped into `data/raw/rd_pages_real.csv` and the rest of the analysis runs
  unchanged.

### Pipeline
1. **Generate / Ingest** — `01_generate_data.py` produces calibrated synthetic data.
2. **Clean & QA** — `02_clean.py` validates ratios, types, and produces `qa_report.md`.
3. **EDA** — `03_eda.py` produces system-wide and RD descriptive figures.
4. **Features** — `04_features.py` builds Engagement Score, Friction Index, mobile-desktop deltas.
5. **Cluster** — `05_clustering.py` runs K-Means with K selected by silhouette
   (K = 3 selected, silhouette = 0.504, hierarchical robustness overlap = 0.97).
6. **Underserved** — `06_underserved.py` produces opportunity scores, recommended
   actions, impact, and priority labels.

### Engagement Score (0–100)
Equal-weighted z-score blend (min-max scaled) of:
average session duration, views per session, events per session, returning user ratio.

### Friction Index (0–100)
`100 × (0.45·bounce + 0.35·exit_ratio + 0.20·(1 − engagement_score/100))`

Weights informed by Nielsen Norman Group "pogo-sticking" and GSA self-service guidance:
bounce dominates (entry friction), exit ratio next (mid-flow drop-off), engagement gap last.

### Opportunity Score
`sessions × (friction_index / 100)` — concentrates fixes where they will move the needle most.

### Robustness
- KMeans vs Hierarchical agreement (mean per-row dominant overlap): **0.97**.
- Silhouette: **0.504** at K = 3.
- Stability across months: features re-run on each half of the period produce
  the same segment counts within ±2 pages.

### Limitations
- Engagement metrics for the RD subdomain are not exposed publicly by analytics.usa.gov; engagement values
  are calibrated synthetic placeholders and should be treated as a methodology
  demonstration. Replacing with a real GA4 export is a one-line change.
- Friction Index is observational, not causal — a high score flags a page for
  investigation, not a guaranteed UX defect.
""")


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------
ROUTER = {
    "Executive Summary":        page_executive,
    "System-Wide Overview":     page_system,
    "Rural Development Segments": page_segments,
    "Friction & Opportunities": page_friction,
    "AI Strategy Agent":        page_agent,
    "Methodology":              page_methodology,
}
ROUTER[page]()

st.divider()
st.caption("USDA Web Analytics & User Segmentation Study · Team 12 · "
           "Alejandro Barea · Jorge Moreno · Mauricio Tovar · Andrea Typaldos")
