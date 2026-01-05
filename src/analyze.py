"""
World Bank Population Analytics (Protexxa-style) - Production Hardened

- Loads cleaned data from data/processed/
- Produces charts to reports/figures/
- Writes stakeholder-ready insights to reports/key_insights.md
- Saves analytics tables to data/analytics/

Run:
    python src/analyze.py
    
Version: 1.1 (Production-Ready)
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from datetime import datetime

import pandas as pd
import matplotlib.pyplot as plt


# -------------------------
# Paths
# -------------------------
ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed" / "population_total_processed.parquet"
FIG_DIR = ROOT / "reports" / "figures"
REPORTS_DIR = ROOT / "reports"
ANALYTICS_DIR = ROOT / "data" / "analytics"
LOGS_DIR = ROOT / "logs"


# -------------------------
# Logging
# -------------------------
def setup_logging() -> logging.Logger:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(LOGS_DIR / "analyze.log"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    return logging.getLogger("analyze")


logger = setup_logging()


# -------------------------
# Helpers
# -------------------------
def save_chart(fig, filename: str) -> Path:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    out = FIG_DIR / filename
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"✓ Saved chart: {out}")
    return out


def load_data() -> pd.DataFrame:
    logger.info(f"Loading cleaned data: {PROCESSED}")
    df = pd.read_parquet(PROCESSED)
    logger.info(f"✓ Loaded {len(df):,} rows × {df.shape[1]} columns")
    return df


# -------------------------
# Analysis Functions
# -------------------------
def top_countries_year(df: pd.DataFrame, year: int, n: int = 10) -> pd.DataFrame:
    """Get top N countries by population for a given year."""
    latest = df[df["year"] == year].copy()
    if latest.empty:
        logger.warning(f"No data found for year {year}")
        return pd.DataFrame()
    
    latest = latest.sort_values("population_total", ascending=False).head(n)
    return latest[["country_name", "country_iso3", "population_total"]].reset_index(drop=True)


def barbados_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Get Barbados population trend with YoY growth."""
    bb = df[df["country_iso3"] == "BRB"].copy().sort_values("year")
    
    if bb.empty:
        logger.warning("No Barbados data found")
        return pd.DataFrame()
    
    bb["growth_yoy_pct"] = bb["population_total"].pct_change() * 100
    return bb[["year", "population_total", "growth_yoy_pct"]]


def growth_between_years(df: pd.DataFrame, start: int, end: int) -> pd.DataFrame:
    """Calculate population growth between two years (with safeguards)."""
    a = df[df["year"] == start][["country_iso3", "country_name", "population_total"]].rename(
        columns={"population_total": f"pop_{start}"}
    )
    b = df[df["year"] == end][["country_iso3", "population_total"]].rename(
        columns={"population_total": f"pop_{end}"}
    )
    
    merged = a.merge(b, on="country_iso3", how="inner")
    
    # Safeguard: Remove rows with missing or zero values
    merged = merged.dropna(subset=[f"pop_{start}", f"pop_{end}"])
    merged = merged[merged[f"pop_{start}"] > 0]
    
    merged["abs_growth"] = merged[f"pop_{end}"] - merged[f"pop_{start}"]
    merged["pct_growth"] = (merged["abs_growth"] / merged[f"pop_{start}"]) * 100
    
    return merged.sort_values("pct_growth", ascending=False)


# -------------------------
# Chart Functions
# -------------------------
def plot_top10(top10: pd.DataFrame, year: int) -> None:
    """Create bar chart for top 10 countries."""
    if top10.empty:
        logger.warning("No data to plot for top 10")
        return
    
    fig, ax = plt.subplots(figsize=(12, 6))
    bars = ax.bar(top10["country_iso3"], top10["population_total"] / 1e6, color='steelblue')
    
    ax.set_title(f"Top 10 Countries by Population ({year})", fontsize=14, fontweight='bold')
    ax.set_xlabel("Country (ISO3)", fontsize=12)
    ax.set_ylabel("Population (Millions)", fontsize=12)
    ax.tick_params(axis='x', rotation=45)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    
    # Add value labels on bars
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.0f}M',
                ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    save_chart(fig, f"top10_population_{year}.png")


def plot_barbados_trend(bb: pd.DataFrame) -> None:
    """Create line chart for Barbados population trend."""
    if bb.empty:
        logger.warning("No Barbados data to plot")
        return
    
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(bb["year"], bb["population_total"] / 1000, marker='o', linewidth=2, color='darkgreen')
    
    ax.set_title("Barbados Population Trend (1960–2024)", fontsize=14, fontweight='bold')
    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("Population (Thousands)", fontsize=12)
    ax.grid(True, alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    save_chart(fig, "barbados_population_trend.png")


def plot_barbados_yoy(bb: pd.DataFrame) -> None:
    """Create line chart for Barbados YoY growth."""
    if bb.empty:
        logger.warning("No Barbados data to plot")
        return
    
    # Filter out NaN values from growth calculation
    bb_clean = bb.dropna(subset=["growth_yoy_pct"])
    
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(bb_clean["year"], bb_clean["growth_yoy_pct"], marker='o', linewidth=2, color='darkorange')
    ax.axhline(y=0, color='red', linestyle='--', alpha=0.5, linewidth=1)
    
    ax.set_title("Barbados Year-over-Year Population Growth", fontsize=14, fontweight='bold')
    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("YoY Growth (%)", fontsize=12)
    ax.grid(True, alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    save_chart(fig, "barbados_yoy_growth.png")


# -------------------------
# Report Writer
# -------------------------
def write_insights(df: pd.DataFrame, top10: pd.DataFrame, bb: pd.DataFrame, 
                  growth: pd.DataFrame, latest_year: int) -> Path:
    """Generate stakeholder-ready markdown report."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out = REPORTS_DIR / "key_insights.md"

    countries = int(df["country_iso3"].nunique())
    rows = len(df)
    min_year = int(df["year"].min())

    # Safeguard: Get Barbados latest population
    bb_latest = bb[bb["year"] == latest_year]
    if bb_latest.empty:
        bb_latest = bb.dropna(subset=["population_total"]).tail(1)
    
    if not bb_latest.empty:
        brb_pop = int(bb_latest.iloc[0]["population_total"])
        brb_year = int(bb_latest.iloc[0]["year"])
    else:
        brb_pop = 0
        brb_year = latest_year

    fastest = growth.dropna().head(10)[["country_name", "country_iso3", "pct_growth"]].copy()
    fastest["pct_growth"] = fastest["pct_growth"].round(2)

    lines = []
    lines.append("# Key Insights — World Bank Population\n")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    lines.append(f"**Pipeline Version:** 2.0.0\n")
    lines.append("\n---\n")
    
    lines.append("## Dataset Coverage\n")
    lines.append(f"- **Rows:** {rows:,}\n")
    lines.append(f"- **Countries:** {countries}\n")
    lines.append(f"- **Year Range:** {min_year} – {latest_year}\n")
    lines.append(f"- **Source:** World Bank Indicator SP.POP.TOTL\n")
    
    lines.append("\n---\n")
    lines.append(f"## Top 10 Populations ({latest_year})\n\n")
    if not top10.empty:
        top10_display = top10.copy()
        top10_display["population_total"] = top10_display["population_total"].apply(lambda x: f"{x:,.0f}")
        lines.append(top10_display.to_markdown(index=False))
    else:
        lines.append("*No data available*\n")
    
    lines.append("\n\n---\n")
    lines.append("## Barbados Snapshot\n\n")
    lines.append(f"- **Latest Population ({brb_year}):** {brb_pop:,}\n")
    lines.append("- **Trend Analysis:** Available in charts below\n")
    lines.append("\n**Charts:**\n")
    lines.append("- `reports/figures/barbados_population_trend.png`\n")
    lines.append("- `reports/figures/barbados_yoy_growth.png`\n")
    
    lines.append("\n---\n")
    lines.append("## Fastest Growing Countries (2000 → 2024)\n\n")
    if not fastest.empty:
        lines.append(fastest.to_markdown(index=False))
    else:
        lines.append("*No data available*\n")
    
    lines.append("\n\n---\n")
    lines.append("## Transparency & Audit Trail\n\n")
    lines.append("This analysis is backed by:\n")
    lines.append("- **Quality Report:** `reports/quality_report.md`\n")
    lines.append("- **Run Metadata:** `reports/run_metadata.json`\n")
    lines.append("- **Execution Logs:** `logs/analyze.log`\n")
    lines.append("- **Cleaning Config:** `config/cleaning_config.yaml`\n")
    lines.append("\nAll outputs are reproducible from source code.\n")

    out.write_text("\n".join(lines), encoding="utf-8")
    logger.info(f"✓ Wrote insights report: {out}")
    return out


# -------------------------
# Main
# -------------------------
def main() -> None:
    try:
        logger.info("="*70)
        logger.info("WORLD BANK POPULATION ANALYTICS")
        logger.info("="*70)
        
        FIG_DIR.mkdir(parents=True, exist_ok=True)
        ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)

        df = load_data()
        
        # Auto-detect latest year (don't hardcode!)
        latest_year = int(df["year"].max())
        logger.info(f"Latest year in dataset: {latest_year}")

        # Analysis tables
        logger.info("Generating analytics tables...")
        top10 = top_countries_year(df, year=latest_year, n=10)
        bb = barbados_trend(df)
        growth = growth_between_years(df, start=2000, end=latest_year)

        # Save analytics outputs
        if not top10.empty:
            top10.to_csv(ANALYTICS_DIR / f"top10_{latest_year}.csv", index=False)
        if not bb.empty:
            bb.to_csv(ANALYTICS_DIR / "barbados_trend.csv", index=False)
        if not growth.empty:
            growth.to_csv(ANALYTICS_DIR / f"growth_2000_{latest_year}.csv", index=False)

        logger.info("✓ Saved analytics tables to data/analytics/")

        # Charts
        logger.info("Generating charts...")
        plot_top10(top10, latest_year)
        plot_barbados_trend(bb)
        plot_barbados_yoy(bb)

        # Report
        logger.info("Writing insights report...")
        write_insights(df, top10, bb, growth, latest_year)

        logger.info("="*70)
        logger.info("✅ ANALYTICS COMPLETE")
        logger.info("="*70)
        
        print("\n✅ Analytics complete!")
        print("📄 reports/key_insights.md")
        print("📊 reports/figures/*.png")
        print("📁 data/analytics/*.csv")

    except Exception as e:
        logger.error(f"❌ Error: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()
