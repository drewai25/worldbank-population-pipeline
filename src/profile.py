"""
Data Inspection & Profiling Script

Profiles raw data before cleaning to make informed decisions.

Usage:
    python src/inspect.py

Author: Drew AI
Date: 2026-01-02
"""

import logging
import sys
from pathlib import Path
from datetime import datetime

import pandas as pd
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
REPORTS_DIR = ROOT / "reports"
LOGS_DIR = ROOT / "logs"


def setup_logging():
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(LOGS_DIR / 'inspect.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)


logger = setup_logging()


def profile_data(df: pd.DataFrame) -> dict:
    """Generate comprehensive data profile."""
    
    profile = {
        'basic_info': {
            'rows': len(df),
            'columns': len(df.columns),
            'memory_mb': df.memory_usage(deep=True).sum() / 1024 / 1024
        },
        'columns': {},
        'missing': {},
        'duplicates': {},
        'types': {}
    }
    
    for col in df.columns:
        col_data = df[col]
        
        profile['columns'][col] = {
            'dtype': str(col_data.dtype),
            'unique': col_data.nunique(),
            'missing': col_data.isnull().sum(),
            'missing_pct': (col_data.isnull().sum() / len(df)) * 100
        }
        
        if pd.api.types.is_numeric_dtype(col_data):
            profile['columns'][col].update({
                'min': col_data.min(),
                'max': col_data.max(),
                'mean': col_data.mean(),
                'median': col_data.median(),
                'std': col_data.std()
            })
    
    duplicates = df.duplicated(subset=['country_id', 'year']).sum()
    profile['duplicates'] = {
        'count': duplicates,
        'percentage': (duplicates / len(df)) * 100
    }
    
    return profile


def generate_report(df: pd.DataFrame, profile: dict):
    """Generate markdown inspection report."""
    
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORTS_DIR / "data_profile.md"
    
    report = f"""# Data Inspection Report

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**File:** `data/raw/population_total_raw.parquet`

---

## Summary

| Metric | Value |
|--------|-------|
| **Total Rows** | {profile['basic_info']['rows']:,} |
| **Total Columns** | {profile['basic_info']['columns']} |
| **Memory Usage** | {profile['basic_info']['memory_mb']:.2f} MB |
| **Duplicates** | {profile['duplicates']['count']:,} ({profile['duplicates']['percentage']:.2f}%) |

---

## Column Analysis

"""
    
    for col, info in profile['columns'].items():
        report += f"### {col}\n\n"
        report += f"- **Type:** `{info['dtype']}`\n"
        report += f"- **Unique Values:** {info['unique']:,}\n"
        report += f"- **Missing:** {info['missing']:,} ({info['missing_pct']:.2f}%)\n"
        
        if 'min' in info:
            report += f"- **Range:** {info['min']} to {info['max']}\n"
            report += f"- **Mean:** {info['mean']:.2f}\n"
            report += f"- **Median:** {info['median']:.2f}\n"
        
        report += "\n"
    
    report += """---

## Recommendations

Based on this profile:

1. **Duplicates:** Review duplicate handling strategy
2. **Missing Values:** Consider imputation method for population_total
3. **Data Types:** Verify numeric types are appropriate
4. **Aggregates:** Filter non-country entities before analysis

---

**Next Step:** Review this report, then run `python src/clean.py`
"""
    
    with open(report_path, 'w') as f:
        f.write(report)
    
    logger.info(f"Report saved: {report_path}")


def main():
    logger.info("="*70)
    logger.info("DATA INSPECTION & PROFILING")
    logger.info("="*70)
    
    try:
        input_file = RAW_DIR / "population_total_raw.parquet"
        logger.info(f"Loading: {input_file}")
        
        df = pd.read_parquet(input_file)
        logger.info(f"Loaded {len(df):,} rows × {len(df.columns)} columns")
        
        logger.info("Profiling data...")
        profile = profile_data(df)
        
        logger.info("Generating report...")
        generate_report(df, profile)
        
        logger.info("="*70)
        logger.info("✅ INSPECTION COMPLETE")
        logger.info(f"   Report: reports/data_profile.md")
        logger.info("="*70)
        
        print("\n✅ Inspection complete!")
        print("📊 Check reports/data_profile.md for full analysis")
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
