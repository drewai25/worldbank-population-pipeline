# World Bank Population Data Pipeline

**Production-grade ETL pipeline for World Bank population data with complete audit trail and stakeholder-ready outputs.**

---

## 📊 Overview

This pipeline processes World Bank total population data (indicator SP.POP.TOTL) covering 217 countries from 1960–2024. It demonstrates enterprise-level data engineering practices including:

- Dual-source ingestion (API + CSV validation)
- Config-driven cleaning with full transparency
- Year-grouped outlier detection (statistically sound for time-series)
- Professional visualizations and analytics
- Executive-ready Word document deliverable
- Complete audit trail and reproducibility

---

## 🏗️ Pipeline Architecture
```
Raw Data (API/CSV)
    ↓
Profiling Layer (data inspection)
    ↓
Cleaning Layer (config-driven, audit-logged)
    ↓
Analytics Layer (insights + visualizations)
    ↓
Stakeholder Reports (Markdown + Word)
```

---

## 📁 Project Structure
```
population-data-pipeline/
├── config/
│   └── cleaning_config.yaml          # Transparent cleaning rules
├── data/
│   ├── raw/                           # Original data (17,290 rows)
│   ├── processed/                     # Cleaned data (14,105 rows)
│   └── analytics/                     # Analysis outputs (CSV)
├── logs/                              # Complete audit trail
├── reports/
│   ├── figures/                       # Professional charts (PNG)
│   ├── quality_report.md              # Data quality metrics
│   ├── key_insights.md                # Stakeholder summary
│   └── WorldBank_Population_Report.docx  # Executive deliverable
└── src/
    ├── ingest.py                      # Data acquisition
    ├── profile.py                     # Data profiling
    ├── clean.py                       # Cleaning pipeline
    ├── analyze.py                     # Analytics & visualizations
    └── report_word.py                 # Word report generator
```

---

## 🚀 Quick Start

### Prerequisites
```bash
python 3.12+
pip install pandas pyarrow pyyaml matplotlib tabulate python-docx
```

### Run Pipeline

**Step 1: Data Ingestion**
```bash
python src/ingest.py
```
- Downloads World Bank data via API
- Validates against CSV backup
- Output: `data/raw/population_total_raw.parquet`

**Step 2: Data Profiling (Optional)**
```bash
python src/profile.py
```
- Inspects raw data before cleaning
- Output: `reports/data_profile.md`

**Step 3: Data Cleaning**
```bash
python src/clean.py
```
- Applies config-driven transformations
- Outputs: `data/processed/`, `reports/quality_report.md`, `logs/clean.log`

**Step 4: Analytics**
```bash
python src/analyze.py
```
- Generates insights and visualizations
- Outputs: `reports/figures/`, `data/analytics/`, `reports/key_insights.md`

**Step 5: Executive Report**
```bash
python src/report_word.py
```
- Creates stakeholder-ready Word document
- Output: `reports/WorldBank_Population_Report.docx`

---

## 📊 Key Outputs

| Output | Description | Location |
|--------|-------------|----------|
| **Processed Data** | Clean Parquet dataset (14,105 rows) | `data/processed/population_total_processed.parquet` |
| **Quality Report** | Audit-proof data quality metrics | `reports/quality_report.md` |
| **Analytics Tables** | Top 10, Barbados trend, Growth rates | `data/analytics/*.csv` |
| **Visualizations** | Professional charts | `reports/figures/*.png` |
| **Executive Report** | Word document with charts + audit trail | `reports/WorldBank_Population_Report.docx` |

---

## 🔍 Data Quality

- **Input:** 17,290 rows (266 entities)
- **Output:** 14,105 rows (217 countries)
- **Removed:** 49 aggregate entities (regions, income groups)
- **Missing Values:** 30 imputed (0.21%) using median strategy
- **Outliers:** 1,773 flagged (12.57%) using year-grouped IQR
- **Quality Score:** 100/100

---

## 📈 Key Insights

- **Top 3 Countries (2024):** India (1.45B), China (1.41B), USA (340M)
- **Barbados Population (2024):** 282,467
- **Fastest Growth (2000-2024):** Qatar (+343%), UAE (+214%), Eq. Guinea (+169%)

---

## 🛡️ Audit Trail & Reproducibility

All transformations are:
- ✅ Documented in `config/cleaning_config.yaml`
- ✅ Logged in `logs/*.log`
- ✅ Captured in `reports/run_metadata.json`
- ✅ Reproducible from source code

---

## 🎓 Built For

Barbados Graduate Fellowship Program (Jan-Apr 2026)  
Demonstrates production-grade data engineering practices suitable for:
- Government ministries (MIST)
- Financial institutions (Protexxa-style compliance)
- Enterprise data teams

---

## 📝 License

Data: World Bank Open Data (CC BY 4.0)  
Pipeline: Educational/Portfolio Use

---

## 👤 Author

Built as a fellowship preparation project demonstrating:
- ETL pipeline design
- Statistical rigor (year-grouped outliers)
- Audit-ready reporting
- Stakeholder communication

