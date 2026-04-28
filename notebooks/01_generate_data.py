"""
01_generate_data.py
-------------------
Generate a calibrated synthetic page-level analytics dataset for the
USDA Rural Development website covering Jan 2025 - Jan 2026.

The schema mirrors a Google Analytics 4 page-level export and is
calibrated to public government-site benchmarks (GSA/DAP) so the
clustering, friction, and segmentation methodology proposed in the
Team 12 midterm can be demonstrated end-to-end.

NOTE: This is *synthetic* data. It is intended for methodology
demonstration and to power the interactive app + agent. Real GA4
exports can be dropped into data/raw/rd_pages_real.csv to replace it
(see data_dictionary.md).

Outputs:
    data/raw/rd_pages_synth.csv   -- raw simulated page rows
"""
from __future__ import annotations

import os
import random
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
random.seed(SEED)
np.random.seed(SEED)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Real Rural Development page taxonomy
# ---------------------------------------------------------------------------
# Programs and representative page paths, based on rd.usda.gov structure.
# Each tuple: (program_area, page_title, page_path, page_type, base_traffic_weight)
# page_type values: hub, landing, info, application, reference, training, contact

PAGES = [
    # --- Single Family Housing -------------------------------------------------
    ("Single Family Housing", "Single Family Housing Programs",
     "/programs-services/single-family-housing-programs", "hub", 950),
    ("Single Family Housing", "Single Family Housing Guaranteed Loan Program",
     "/programs-services/single-family-housing-guaranteed-loan-program", "landing", 1000),
    ("Single Family Housing", "Single Family Housing Direct Home Loans",
     "/programs-services/single-family-housing-direct-home-loans", "landing", 540),
    ("Single Family Housing", "Single Family Housing Repair Loans & Grants",
     "/programs-services/single-family-housing-repair-loans-grants", "landing", 480),
    ("Single Family Housing", "Mutual Self-Help Housing Technical Assistance Grants",
     "/programs-services/mutual-self-help-housing-technical-assistance-grants", "info", 90),
    ("Single Family Housing", "Single Family Housing Income Eligibility",
     "/programs-services/single-family-housing-income-eligibility", "reference", 380),
    ("Single Family Housing", "How to Apply for Single Family Housing Direct Loan",
     "/programs-services/single-family-housing-direct-home-loans/how-to-apply", "application", 290),
    ("Single Family Housing", "Property Eligibility - Single Family Housing",
     "/programs-services/single-family-housing-programs/property-eligibility", "reference", 410),
    ("Single Family Housing", "Approved Lenders - Single Family Housing Guaranteed",
     "/programs-services/single-family-housing-guaranteed-loan-program/approved-lenders", "reference", 220),
    ("Single Family Housing", "Single Family Housing FAQ",
     "/programs-services/single-family-housing-programs/faq", "info", 165),

    # --- Multi-Family Housing --------------------------------------------------
    ("Multi-Family Housing", "Multi-Family Housing Programs",
     "/programs-services/multi-family-housing-programs", "hub", 220),
    ("Multi-Family Housing", "Multi-Family Housing Direct Loans",
     "/programs-services/multi-family-housing-direct-loans", "landing", 130),
    ("Multi-Family Housing", "Multi-Family Housing Guaranteed Rental Housing Program",
     "/programs-services/multi-family-housing-loan-guarantees", "landing", 110),
    ("Multi-Family Housing", "Farm Labor Housing Direct Loans & Grants",
     "/programs-services/farm-labor-housing-direct-loans-grants", "info", 65),
    ("Multi-Family Housing", "Rural Rental Assistance Program",
     "/programs-services/rural-rental-assistance-program", "landing", 180),
    ("Multi-Family Housing", "Multi-Family Housing Preservation & Revitalization",
     "/programs-services/multi-family-housing-preservation-revitalization-restructuring-loans-grants", "info", 55),
    ("Multi-Family Housing", "Multi-Family Housing Income Limits",
     "/programs-services/multi-family-housing-programs/income-limits", "reference", 95),

    # --- Business Programs -----------------------------------------------------
    ("Business Programs", "Rural Business Programs",
     "/programs-services/business-programs", "hub", 380),
    ("Business Programs", "Business & Industry Loan Guarantees",
     "/programs-services/business-industry-loan-guarantees", "landing", 250),
    ("Business Programs", "Rural Business Development Grants",
     "/programs-services/rural-business-development-grants", "landing", 220),
    ("Business Programs", "Value-Added Producer Grants",
     "/programs-services/value-added-producer-grants", "landing", 180),
    ("Business Programs", "Rural Microentrepreneur Assistance Program",
     "/programs-services/rural-microentrepreneur-assistance-program", "info", 110),
    ("Business Programs", "Rural Cooperative Development Grants",
     "/programs-services/rural-cooperative-development-grants", "info", 90),
    ("Business Programs", "How to Apply - Business Programs",
     "/programs-services/business-programs/how-to-apply", "application", 140),
    ("Business Programs", "Business Programs Eligibility",
     "/programs-services/business-programs/eligibility", "reference", 130),

    # --- Energy Programs -------------------------------------------------------
    ("Energy Programs", "Rural Energy for America Program (REAP)",
     "/programs-services/rural-energy-america-program-renewable-energy-systems-energy-efficiency", "landing", 320),
    ("Energy Programs", "REAP Renewable Energy Systems & Energy Efficiency Improvements",
     "/programs-services/energy-programs/rural-energy-america-program-renewable-energy", "landing", 180),
    ("Energy Programs", "Higher Blends Infrastructure Incentive Program",
     "/programs-services/higher-blends-infrastructure-incentive-program", "info", 70),
    ("Energy Programs", "Bioenergy Program for Advanced Biofuels",
     "/programs-services/bioenergy-program-advanced-biofuels", "info", 50),
    ("Energy Programs", "Energy Programs Application Resources",
     "/programs-services/energy-programs/application-resources", "application", 95),

    # --- Community Facilities --------------------------------------------------
    ("Community Facilities", "Community Facilities Programs",
     "/programs-services/community-facilities-programs", "hub", 230),
    ("Community Facilities", "Community Facilities Direct Loan & Grant Program",
     "/programs-services/community-facilities-direct-loan-grant-program", "landing", 200),
    ("Community Facilities", "Community Facilities Guaranteed Loan Program",
     "/programs-services/community-facilities-guaranteed-loan-program", "landing", 110),
    ("Community Facilities", "Community Facilities Technical Assistance & Training Grants",
     "/programs-services/community-facilities-technical-assistance-training-grants", "info", 75),
    ("Community Facilities", "Tribal College Initiative Grants",
     "/programs-services/tribal-college-initiative-grants", "info", 35),

    # --- Water & Environmental -------------------------------------------------
    ("Water & Environmental", "Water & Environmental Programs",
     "/programs-services/water-environmental-programs", "hub", 180),
    ("Water & Environmental", "Water & Waste Disposal Loan & Grant Program",
     "/programs-services/water-waste-disposal-loan-grant-program", "landing", 150),
    ("Water & Environmental", "Water & Waste Disposal Predevelopment Planning Grants",
     "/programs-services/water-waste-disposal-predevelopment-planning-grants", "info", 55),
    ("Water & Environmental", "Emergency Community Water Assistance Grants",
     "/programs-services/emergency-community-water-assistance-grants", "info", 65),
    ("Water & Environmental", "Household Water Well System Grants",
     "/programs-services/household-water-well-system-grants", "info", 70),

    # --- Electric --------------------------------------------------------------
    ("Electric Programs", "Electric Programs",
     "/programs-services/electric-programs", "hub", 95),
    ("Electric Programs", "Electric Infrastructure Loan & Loan Guarantee Program",
     "/programs-services/electric-infrastructure-loan-loan-guarantee-program", "landing", 70),
    ("Electric Programs", "Energy Efficiency & Conservation Loan Program",
     "/programs-services/energy-efficiency-conservation-loan-program", "info", 55),
    ("Electric Programs", "Rural Energy Savings Program",
     "/programs-services/rural-energy-savings-program", "info", 45),

    # --- Telecommunications ----------------------------------------------------
    ("Telecommunications", "Telecommunications Programs",
     "/programs-services/telecommunications-programs", "hub", 120),
    ("Telecommunications", "ReConnect Loan & Grant Program",
     "/programs-services/reconnect-loan-grant-program", "landing", 195),
    ("Telecommunications", "Distance Learning & Telemedicine Grants",
     "/programs-services/distance-learning-telemedicine-grants", "landing", 130),
    ("Telecommunications", "Community Connect Grants",
     "/programs-services/community-connect-grants", "info", 80),
    ("Telecommunications", "Rural Broadband Access Loans",
     "/programs-services/rural-broadband-access-loans-loan-guarantees", "info", 95),

    # --- Cross-cutting / Navigation -------------------------------------------
    ("Navigation", "Home", "/", "hub", 870),
    ("Navigation", "All Programs & Services", "/programs-services", "hub", 380),
    ("Navigation", "State Offices", "/contact-us/state-offices", "contact", 295),
    ("Navigation", "Contact Us", "/contact-us", "contact", 165),
    ("Navigation", "Newsroom", "/newsroom", "info", 110),
    ("Navigation", "About RD", "/about-rd", "info", 130),
    ("Navigation", "Careers at RD", "/careers", "info", 60),

    # --- Lenders / Partners ----------------------------------------------------
    ("Lenders & Partners", "Lenders Page",
     "/page/lenders", "hub", 360),
    ("Lenders & Partners", "USDA LINC Training & Resource Library",
     "/usda-linc-training-resource-library", "training", 480),
    ("Lenders & Partners", "Lender Portal Login (LINC)",
     "/usda-linc-training-resource-library/login", "application", 340),
    ("Lenders & Partners", "Approved Multi-Family Lenders",
     "/page/approved-multi-family-lenders", "reference", 100),

    # --- Forms / Handbooks / Resources ----------------------------------------
    ("Forms & Resources", "Forms",
     "/resources/forms", "reference", 220),
    ("Forms & Resources", "Handbooks",
     "/resources/directives/handbooks", "reference", 280),
    ("Forms & Resources", "Regulations & Guidance",
     "/resources/directives/regulations", "reference", 150),
    ("Forms & Resources", "Notices",
     "/resources/directives/notices", "reference", 110),
    ("Forms & Resources", "Reports",
     "/resources/reports", "reference", 90),

    # --- Disaster / Special ----------------------------------------------------
    ("Disaster Assistance", "Disaster Assistance Programs",
     "/disaster-assistance", "landing", 130),
    ("Disaster Assistance", "Disaster Recovery Resources for Rural Communities",
     "/disaster-assistance/recovery-resources", "info", 75),
]

# ---------------------------------------------------------------------------
# 2. Calibration parameters by page_type and device
# ---------------------------------------------------------------------------
# (mean, std) for each metric. Calibrated to public government-site
# benchmarks. Engagement is generally lower on mobile.

PAGE_TYPE_PROFILES = {
    # bounce_rate, avg_session_duration_s, views_per_session, returning_ratio, events_per_session
    "hub":        {"bounce": (0.42, 0.07), "dur": (95,  35), "vps": (3.2, 0.9), "ret": (0.30, 0.08), "evps": (5.2, 1.6)},
    "landing":    {"bounce": (0.55, 0.10), "dur": (135, 55), "vps": (2.4, 0.7), "ret": (0.22, 0.07), "evps": (4.4, 1.4)},
    "info":       {"bounce": (0.60, 0.10), "dur": (110, 45), "vps": (1.9, 0.5), "ret": (0.18, 0.06), "evps": (3.5, 1.2)},
    "application":{"bounce": (0.34, 0.08), "dur": (220, 80), "vps": (4.5, 1.2), "ret": (0.42, 0.10), "evps": (8.1, 2.4)},
    "reference":  {"bounce": (0.46, 0.09), "dur": (180, 65), "vps": (3.0, 0.8), "ret": (0.38, 0.10), "evps": (5.6, 1.7)},
    "training":   {"bounce": (0.30, 0.07), "dur": (260, 90), "vps": (5.1, 1.4), "ret": (0.55, 0.10), "evps": (9.8, 2.6)},
    "contact":    {"bounce": (0.65, 0.10), "dur": (60,  25), "vps": (1.6, 0.4), "ret": (0.20, 0.07), "evps": (2.4, 0.8)},
}

DEVICE_MULT = {
    # multipliers applied per device
    "desktop": {"bounce": 1.00, "dur": 1.00, "vps": 1.00, "ret": 1.00, "evps": 1.00, "share": 0.49},
    "mobile":  {"bounce": 1.18, "dur": 0.72, "vps": 0.78, "ret": 0.72, "evps": 0.78, "share": 0.47},
    "tablet":  {"bounce": 1.05, "dur": 0.92, "vps": 0.95, "ret": 0.95, "evps": 0.95, "share": 0.035},
    "smart_tv":{"bounce": 1.30, "dur": 0.55, "vps": 0.55, "ret": 0.40, "evps": 0.50, "share": 0.005},
}

# Monthly seasonality multiplier on traffic (home-buying season higher mid-year)
MONTH_SEASONALITY = {
    1: 0.85, 2: 0.90, 3: 1.05, 4: 1.18, 5: 1.22, 6: 1.18,
    7: 1.10, 8: 1.05, 9: 1.00, 10: 0.95, 11: 0.85, 12: 0.78,
}

# Country distribution -- USDA RD audience is overwhelmingly US
COUNTRIES = [
    ("United States", 0.93), ("Mexico", 0.012), ("India", 0.010),
    ("Canada", 0.008), ("Philippines", 0.006), ("United Kingdom", 0.006),
    ("China", 0.005), ("Other", 0.023),
]

# US states for geographic enrichment (rural-heavy bias)
STATES = [
    ("Texas", 0.060), ("California", 0.070), ("North Carolina", 0.050),
    ("Georgia", 0.045), ("Tennessee", 0.040), ("Florida", 0.045),
    ("Pennsylvania", 0.038), ("Ohio", 0.038), ("Missouri", 0.035),
    ("Kentucky", 0.034), ("Alabama", 0.033), ("Virginia", 0.032),
    ("Iowa", 0.030), ("Oklahoma", 0.028), ("South Carolina", 0.028),
    ("Mississippi", 0.026), ("Arkansas", 0.026), ("Indiana", 0.025),
    ("Michigan", 0.024), ("Louisiana", 0.024), ("Wisconsin", 0.022),
    ("Minnesota", 0.022), ("New York", 0.022), ("Washington", 0.020),
    ("Oregon", 0.018), ("Illinois", 0.018), ("Other", 0.099),
]


def _draw(mean: float, std: float, lo: float, hi: float) -> float:
    """Truncated normal draw, clipped to [lo, hi]."""
    val = np.random.normal(mean, std)
    return float(np.clip(val, lo, hi))


def _weighted_choice(choices):
    labels, weights = zip(*choices)
    return np.random.choice(labels, p=np.array(weights) / sum(weights))


def main() -> None:
    months = pd.date_range("2025-01-01", "2026-01-31", freq="MS")
    rows = []

    for prog, title, path, ptype, weight in PAGES:
        # Pareto noise on page-level base traffic
        page_noise = np.random.lognormal(mean=0.0, sigma=0.20)
        for m in months:
            month_mult = MONTH_SEASONALITY[m.month]
            # Mobile-heavy programs (housing, energy) push mobile share up slightly
            for device, dmult in DEVICE_MULT.items():
                profile = PAGE_TYPE_PROFILES[ptype]
                # Sessions
                base_sessions = weight * 12.5 * month_mult * page_noise * dmult["share"]
                sessions = max(5, int(np.random.normal(base_sessions, base_sessions * 0.18)))
                # Engagement metrics
                bounce = _draw(profile["bounce"][0] * dmult["bounce"], profile["bounce"][1], 0.05, 0.92)
                dur    = _draw(profile["dur"][0]    * dmult["dur"],    profile["dur"][1],    8,    900)
                vps    = _draw(profile["vps"][0]    * dmult["vps"],    profile["vps"][1],    1.05, 12)
                ret    = _draw(profile["ret"][0]    * dmult["ret"],    profile["ret"][1],    0.02, 0.85)
                evps   = _draw(profile["evps"][0]   * dmult["evps"],   profile["evps"][1],   1.0,  20)
                # Counts derived from sessions
                event_count    = int(sessions * evps)
                page_views     = int(sessions * vps)
                returning_users= int(sessions * ret)
                exits          = int(sessions * (bounce * 0.55 + (1 - bounce) * 0.22))
                # Country / state
                country = _weighted_choice(COUNTRIES)
                state   = _weighted_choice(STATES) if country == "United States" else ""

                rows.append({
                    "month":              m.strftime("%Y-%m"),
                    "program_area":       prog,
                    "page_title":         title,
                    "page_path":          path,
                    "page_type":          ptype,
                    "device_category":    device,
                    "country":            country,
                    "state":              state,
                    "sessions":           sessions,
                    "page_views":         page_views,
                    "bounce_rate":        round(bounce, 4),
                    "avg_session_duration_s": round(dur, 1),
                    "views_per_session":  round(vps, 3),
                    "event_count":        event_count,
                    "events_per_session": round(evps, 3),
                    "returning_users":    returning_users,
                    "returning_user_ratio": round(ret, 4),
                    "exits":              exits,
                })

    df = pd.DataFrame(rows)
    out = RAW / "rd_pages_synth.csv"
    df.to_csv(out, index=False)
    print(f"Wrote {len(df):,} rows to {out}")
    print(df.head())
    print("\nProgram area distribution (sessions):")
    print(df.groupby("program_area")["sessions"].sum().sort_values(ascending=False))


if __name__ == "__main__":
    main()
