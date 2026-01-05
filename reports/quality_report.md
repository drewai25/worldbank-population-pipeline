# Data Quality Report — World Bank Population

**Generated:** 2026-01-04 03:59:35  
**Pipeline Version:** 2.0.0

---

## Summary

| Metric | Value |
|--------|-------|
| **Input File** | `population_total_raw.parquet` |
| **Output File** | `population_total_processed.parquet` |
| **Rows (Input)** | 17,290 |
| **Rows (Output)** | 14,105 |
| **Countries** | 217 |
| **Year Range** | 1960 – 2024 |

---

## Data Transformations

### Duplicates Removed
- **Count:** 0 records
- **Strategy:** Keep first

### Aggregates Filtered
- **Count:** 3,185 records (49 aggregate entities)
- **Method:** Filtered using `country_iso3` (removed regional aggregates, income groups, etc.)

### Missing Data


**Raw Data (before filtering):**
- `population_total`: 95 (0.55%)


**Processed Data:**
- No missing values after cleaning


**Note:** Missing values reduced from 95 (raw) to 30 (after aggregate filtering) to 0 (after imputation).





### Outliers

- **Method:** IQR (threshold: 1.5)
- **Action:** flag
- **Flagged:** 1,773 records
- **Interpretation:** Outliers detected within each year (comparing 2024 countries to 2024 countries, not globally). This approach identifies unusual values relative to contemporaneous data, reducing false positives from naturally large countries.

---


## Data Quality Score

- **Average Score:** 100.0/100
- **Records >= 75:** 14,105 (100.0%)

---

## Notes

- Aggregates removed using `country_iso3` filter (ISO3 codes)
- Configuration: `config/cleaning_config.yaml`
- Full logs: `logs/clean.log`

---

**Report End**
