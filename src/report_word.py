"""
Executive Word Report Generator (Protexxa-style)
- Builds a stakeholder-ready DOCX report with tables + charts + audit trail
- Inputs:
    data/processed/population_total_processed.parquet
    data/analytics/top10_2024.csv
    data/analytics/barbados_trend.csv
    data/analytics/growth_2000_2024.csv
    reports/figures/top10_population_2024.png
    reports/figures/barbados_population_trend.png
    reports/figures/barbados_yoy_growth.png
    reports/quality_report.md
    reports/run_metadata.json
- Output:
    reports/WorldBank_Population_Report.docx

Run:
    python src/report_word.py
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pandas as pd
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH


# -------------------------
# Paths
# -------------------------
ROOT = Path(__file__).resolve().parents[1]

PROCESSED_PARQUET = ROOT / "data" / "processed" / "population_total_processed.parquet"

ANALYTICS_DIR = ROOT / "data" / "analytics"
TOP10_CSV = ANALYTICS_DIR / "top10_2024.csv"
BRB_CSV = ANALYTICS_DIR / "barbados_trend.csv"
GROWTH_CSV = ANALYTICS_DIR / "growth_2000_2024.csv"

FIG_DIR = ROOT / "reports" / "figures"
CHART_TOP10 = FIG_DIR / "top10_population_2024.png"
CHART_BRB_TREND = FIG_DIR / "barbados_population_trend.png"
CHART_BRB_YOY = FIG_DIR / "barbados_yoy_growth.png"

REPORTS_DIR = ROOT / "reports"
QUALITY_MD = REPORTS_DIR / "quality_report.md"
RUN_METADATA = REPORTS_DIR / "run_metadata.json"

OUT_DOCX = REPORTS_DIR / "WorldBank_Population_Report.docx"


# -------------------------
# Helpers
# -------------------------
def must_exist(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")


def add_title(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(20)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


def add_subtitle(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.italic = True
    run.font.size = Pt(11)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


def add_h1(doc: Document, text: str) -> None:
    doc.add_paragraph(text, style="Heading 1")


def add_h2(doc: Document, text: str) -> None:
    doc.add_paragraph(text, style="Heading 2")


def add_bullets(doc: Document, items: list[str]) -> None:
    for it in items:
        doc.add_paragraph(it, style="List Bullet")


def add_table_from_df(doc: Document, df: pd.DataFrame, title: str | None = None, max_rows: int = 15) -> None:
    if title:
        add_h2(doc, title)

    df_show = df.head(max_rows).copy()

    # Create table
    table = doc.add_table(rows=1, cols=len(df_show.columns))
    table.style = "Light List Accent 1"

    # Header
    hdr_cells = table.rows[0].cells
    for i, col in enumerate(df_show.columns):
        hdr_cells[i].text = str(col)

    # Rows
    for _, row in df_show.iterrows():
        row_cells = table.add_row().cells
        for i, col in enumerate(df_show.columns):
            val = row[col]
            if pd.isna(val):
                row_cells[i].text = ""
            else:
                # Pretty formatting for large numbers
                if isinstance(val, (int, float)) and "pop" in str(col).lower() or str(col).lower() in ("population_total",):
                    try:
                        row_cells[i].text = f"{int(val):,}"
                    except Exception:
                        row_cells[i].text = str(val)
                elif isinstance(val, (int, float)) and "pct" in str(col).lower():
                    row_cells[i].text = f"{float(val):.2f}"
                else:
                    row_cells[i].text = str(val)

    doc.add_paragraph()  # spacing


def add_picture_if_exists(doc: Document, path: Path, caption: str, width_inches: float = 6.5) -> None:
    must_exist(path)
    doc.add_picture(str(path), width=Inches(width_inches))
    cap = doc.add_paragraph(caption)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.runs[0].italic = True
    doc.add_paragraph()


def safe_read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def load_run_metadata() -> dict:
    must_exist(RUN_METADATA)
    return json.loads(RUN_METADATA.read_text(encoding="utf-8"))


# -------------------------
# Build report
# -------------------------
def main() -> None:
    # Required inputs
    for p in [
        PROCESSED_PARQUET,
        TOP10_CSV,
        BRB_CSV,
        GROWTH_CSV,
        CHART_TOP10,
        CHART_BRB_TREND,
        CHART_BRB_YOY,
        QUALITY_MD,
        RUN_METADATA,
    ]:
        must_exist(p)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # Load data
    df = pd.read_parquet(PROCESSED_PARQUET)
    top10 = pd.read_csv(TOP10_CSV)
    brb = pd.read_csv(BRB_CSV)
    growth = pd.read_csv(GROWTH_CSV)

    meta = load_run_metadata()
    pipeline_version = meta.get("pipeline_version", "unknown")
    run_ts = meta.get("run_timestamp", "")

    # Coverage stats
    rows = int(len(df))
    countries = int(df["country_iso3"].nunique())
    year_min = int(df["year"].min())
    year_max = int(df["year"].max())

    # Barbados snapshot
    brb_latest = df[df["country_iso3"] == "BRB"].sort_values("year").tail(1)
    brb_latest_pop = None
    if len(brb_latest) == 1:
        brb_latest_pop = int(float(brb_latest.iloc[0]["population_total"]))

    # Outliers summary
    outliers_flagged = int(df["population_total_is_outlier"].sum()) if "population_total_is_outlier" in df.columns else 0
    outlier_pct = (outliers_flagged / rows * 100) if rows else 0.0

    # Build DOCX
    doc = Document()

    # Title page
    add_title(doc, "World Bank Population Report")
    add_subtitle(doc, "Stakeholder Overview (Executive Summary + Analytics + Audit Trail)")
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Pipeline Version: {pipeline_version}")
    r.font.size = Pt(10)

    if run_ts:
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r2 = p2.add_run(f"Data Run Timestamp: {run_ts}")
        r2.font.size = Pt(10)

    doc.add_page_break()

    # Executive summary
    add_h1(doc, "1. Executive Summary")
    doc.add_paragraph(
        "This report summarizes the World Bank total population indicator dataset (SP.POP.TOTL), "
        "including dataset coverage, key insights, and a transparent audit trail of cleaning and processing steps."
    )
    bullets = [
        f"Coverage: {rows:,} records across {countries} countries from {year_min} to {year_max}.",
        "Aggregate entities (regions/income groups) were removed to ensure country-only analytics.",
        "Missing values were imputed using a median strategy for stability and repeatability.",
        f"Outliers were flagged (not removed) using IQR-by-year to avoid false positives from naturally large countries "
        f"({outliers_flagged:,} flagged; {outlier_pct:.2f}% of records).",
        "Outputs include reusable analytics tables, publication-ready charts, and full reproducibility artifacts.",
    ]
    add_bullets(doc, bullets)

    # Coverage section
    add_h1(doc, "2. Dataset Coverage")
    cov_tbl = pd.DataFrame(
        [
            ["Rows", f"{rows:,}"],
            ["Countries", f"{countries}"],
            ["Year Range", f"{year_min}–{year_max}"],
            ["Source", "World Bank Indicator SP.POP.TOTL"],
            ["Primary Output", "data/processed/population_total_processed.parquet"],
        ],
        columns=["Metric", "Value"],
    )
    add_table_from_df(doc, cov_tbl, title=None, max_rows=20)

    # Cleaning & integrity
    add_h1(doc, "3. Cleaning & Data Integrity Summary")
    doc.add_paragraph("Key cleaning rules applied (transparent and audit-defensible):")
    add_bullets(
        doc,
        [
            "Duplicates: removed using (country_id, year) keys (keep first).",
            "Aggregates filtered: non-country entities removed using ISO3 validation rules.",
            "**Note:** Missing values reduced from 95 (raw) to 30 (after aggregate filtering) to 0 (after imputation).",
            "Outliers: flagged using IQR-by-year (compares countries within the same year).",
        ],
    )

    # Include quality report excerpt (short, not full duplication)
    add_h2(doc, "Quality Report Reference")
    quality_text = safe_read_text(QUALITY_MD)
    if quality_text:
        # keep it short: include first ~40 lines max
        lines = quality_text.splitlines()
        snippet = "\n".join(lines[:40]).strip()
        doc.add_paragraph("Excerpt (full file: reports/quality_report.md):")
        doc.add_paragraph(snippet)
    else:
        doc.add_paragraph("Quality report not found or empty.")

    # Analytics insights
    add_h1(doc, "4. Key Analytics & Insights")

    add_h2(doc, "4.1 Top 10 Countries by Population (Latest Year)")
    doc.add_paragraph(
        f"The chart and table below summarize the most populous countries in {year_max}. "
        "These rankings help contextualize global population distribution."
    )
    add_picture_if_exists(doc, CHART_TOP10, f"Figure 1: Top 10 Countries by Population ({year_max})")
    add_table_from_df(doc, top10, title="Table 1: Top 10 Populations", max_rows=10)

    add_h2(doc, "4.2 Barbados Snapshot")
    if brb_latest_pop is not None:
        doc.add_paragraph(f"Latest Barbados population ({year_max}): {brb_latest_pop:,}.")
    else:
        doc.add_paragraph("Latest Barbados population: unavailable (BRB not found).")

    add_picture_if_exists(doc, CHART_BRB_TREND, "Figure 2: Barbados Population Trend (1960–2024)")
    add_picture_if_exists(doc, CHART_BRB_YOY, "Figure 3: Barbados Year-over-Year Population Growth (%)")

    # Barbados table (trim)
    add_table_from_df(doc, brb, title="Table 2: Barbados Trend (sample)", max_rows=15)

    add_h2(doc, "4.3 Fastest Growing Countries (2000 → 2024)")
    doc.add_paragraph(
        "Growth rates are computed as percentage change between 2000 and 2024. "
        "This view highlights countries with the most rapid population expansion over the period."
    )
    # show top 15
    add_table_from_df(doc, growth.sort_values("pct_growth", ascending=False), title="Table 3: Fastest Growth (Top 15)", max_rows=15)

    # Audit trail
    add_h1(doc, "5. Transparency & Audit Trail")
    add_bullets(
        doc,
        [
            "Cleaning configuration: config/cleaning_config.yaml",
            "Cleaning log: logs/clean.log",
            "Analytics log: logs/analyze.log",
            "Quality report: reports/quality_report.md",
            "Run metadata: reports/run_metadata.json",
            "Analytics outputs: data/analytics/*.csv",
            "Charts: reports/figures/*.png",
        ],
    )
    doc.add_paragraph(
        "All outputs are reproducible from source code using the same configuration and inputs."
    )

    # Save
    doc.save(str(OUT_DOCX))
    print(f"✅ Word report written: {OUT_DOCX}")


if __name__ == "__main__":
    main()
