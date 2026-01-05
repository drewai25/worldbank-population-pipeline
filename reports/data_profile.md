# Data Inspection Report

**Generated:** 2026-01-02 17:00:02
**File:** `data/raw/population_total_raw.parquet`

---

## Summary

| Metric | Value |
|--------|-------|
| **Total Rows** | 17,290 |
| **Total Columns** | 5 |
| **Memory Usage** | 3.01 MB |
| **Duplicates** | 0 (0.00%) |

---

## Column Analysis

### country_id

- **Type:** `object`
- **Unique Values:** 266
- **Missing:** 0 (0.00%)

### country_name

- **Type:** `object`
- **Unique Values:** 266
- **Missing:** 0 (0.00%)

### country_iso3

- **Type:** `object`
- **Unique Values:** 266
- **Missing:** 0 (0.00%)

### year

- **Type:** `Int64`
- **Unique Values:** 65
- **Missing:** 0 (0.00%)
- **Range:** 1960 to 2024
- **Mean:** 1992.00
- **Median:** 1992.00

### population_total

- **Type:** `float64`
- **Unique Values:** 16,997
- **Missing:** 95 (0.55%)
- **Range:** 2715.0 to 8141808945.0
- **Mean:** 218237897.36
- **Median:** 6790788.00

---

## Recommendations

Based on this profile:

1. **Duplicates:** Review duplicate handling strategy
2. **Missing Values:** Consider imputation method for population_total
3. **Data Types:** Verify numeric types are appropriate
4. **Aggregates:** Filter non-country entities before analysis

---

**Next Step:** Review this report, then run `python src/clean.py`
