"""
World Bank Population Data Ingestion (Unified CSV/API)

Usage:
    python src/ingest.py --source csv --csv data/raw/worldbank_population_total.csv
    python src/ingest.py --source api

Author: Drew AI
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd
import requests
from requests.exceptions import RequestException, Timeout, HTTPError


# ============================================================================
# CONFIGURATION
# ============================================================================

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
LOGS_DIR = ROOT / "logs"

WORLD_BANK_API_URL = (
    "https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL"
    "?format=json&per_page=20000"
)

API_TIMEOUT = 60
MAX_RETRIES = 3
RETRY_DELAY = 2

OUTPUT_FILENAME = "population_total_raw.parquet"

EXPECTED_COLUMNS = [
    "country_id",
    "country_name",
    "country_iso3",
    "year",
    "population_total"
]


# ============================================================================
# LOGGING
# ============================================================================

def setup_logging() -> logging.Logger:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(LOGS_DIR / 'ingest.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)

logger = setup_logging()


# ============================================================================
# ARGUMENT PARSING
# ============================================================================

def parse_args():
    parser = argparse.ArgumentParser(description='Ingest World Bank population data')
    parser.add_argument('--source', choices=['csv', 'api'], default='api',
                       help='Data source: csv or api')
    parser.add_argument('--csv', type=str, 
                       default='data/raw/worldbank_population_total.csv',
                       help='Path to CSV file (for csv mode)')
    return parser.parse_args()


# ============================================================================
# CSV MODE
# ============================================================================

def ingest_from_csv(csv_path: Path) -> pd.DataFrame:
    """Ingest from World Bank CSV file."""
    logger.info(f"Reading CSV: {csv_path}")
    
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")
    
    # World Bank CSVs have 4 metadata rows
    df = pd.read_csv(csv_path, skiprows=4, encoding='utf-8', low_memory=False)
    logger.info(f"✓ Loaded CSV: {df.shape[0]:,} rows × {df.shape[1]} columns")
    
    # Transform wide → long format
    year_cols = [col for col in df.columns if col.isdigit()]
    logger.info(f"Found {len(year_cols)} year columns: {min(year_cols)} - {max(year_cols)}")
    
    df_long = df.melt(
        id_vars=['Country Name', 'Country Code'],
        value_vars=year_cols,
        var_name='year',
        value_name='population_total'
    )
    
    # Standardize columns
    df_long = df_long.rename(columns={
        'Country Code': 'country_id',
        'Country Name': 'country_name'
    })
    df_long['country_iso3'] = df_long['country_id']
    df_long = df_long[EXPECTED_COLUMNS]
    
    # Convert types
    df_long['year'] = pd.to_numeric(df_long['year'], errors='coerce').astype('Int64')
    df_long['population_total'] = pd.to_numeric(df_long['population_total'], errors='coerce')
    
    logger.info(f"✓ Transformed to {df_long.shape[0]:,} rows")
    return df_long


# ============================================================================
# API MODE
# ============================================================================

def ingest_from_api() -> pd.DataFrame:
    """Ingest from World Bank JSON API."""
    logger.info("Fetching from World Bank API...")
    logger.info(f"URL: {WORLD_BANK_API_URL}")
    
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(f"Attempt {attempt}/{MAX_RETRIES}...")
            
            response = requests.get(
                WORLD_BANK_API_URL,
                timeout=API_TIMEOUT,
                headers={
                    'User-Agent': 'Fellowship-Practice-Pipeline/1.0',
                    'Accept': 'application/json'
                }
            )
            response.raise_for_status()
            
            logger.info(f"✓ API request successful (Status: {response.status_code})")
            
            payload = response.json()
            if not isinstance(payload, list) or len(payload) < 2:
                raise ValueError("Unexpected API response")
            
            rows = payload[1]
            logger.info(f"✓ Received {len(rows):,} records")
            
            df = pd.json_normalize(rows)
            
            # Standardize columns
            df = df.rename(columns={
                "country.id": "country_id",
                "country.value": "country_name",
                "countryiso3code": "country_iso3",
                "date": "year",
                "value": "population_total",
            })
            df = df[EXPECTED_COLUMNS]
            
            # Convert types
            df['year'] = pd.to_numeric(df['year'], errors='coerce').astype('Int64')
            df['population_total'] = pd.to_numeric(df['population_total'], errors='coerce')
            
            return df
            
        except Timeout:
            logger.warning(f"✗ Timeout on attempt {attempt}")
            if attempt == MAX_RETRIES:
                raise
            import time
            time.sleep(RETRY_DELAY)
            
        except Exception as e:
            logger.warning(f"✗ Attempt {attempt} failed: {e}")
            if attempt == MAX_RETRIES:
                raise
            import time
            time.sleep(RETRY_DELAY)


# ============================================================================
# SHARED - VALIDATION & SAVING
# ============================================================================

def validate_dataframe(df: pd.DataFrame, source: str):
    """Validate ingested data."""
    logger.info("Validating DataFrame...")
    
    if df.empty:
        raise ValueError("DataFrame is empty")
    
    if list(df.columns) != EXPECTED_COLUMNS:
        raise ValueError(f"Column mismatch")
    
    total = len(df)
    null_pop = df['population_total'].isna().sum()
    
    logger.info("=" * 70)
    logger.info(f"Data Quality Metrics (source: {source}):")
    logger.info(f"  Total records: {total:,}")
    logger.info(f"  With population: {total - null_pop:,} ({100*(total-null_pop)/total:.1f}%)")
    logger.info(f"  Countries: {df['country_id'].nunique():,}")
    logger.info(f"  Years: {df['year'].min()} - {df['year'].max()}")
    logger.info("=" * 70)
    logger.info("✓ Validation passed")


def save_parquet(df: pd.DataFrame, output_path: Path):
    """Save to Parquet."""
    logger.info(f"Saving to: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    df.to_parquet(output_path, index=False, compression='snappy', engine='pyarrow')
    
    size_mb = output_path.stat().st_size / 1024 / 1024
    logger.info(f"✓ Saved: {output_path} ({size_mb:.2f} MB, {df.shape[0]:,} rows)")


# ============================================================================
# MAIN
# ============================================================================

def main():
    args = parse_args()
    
    logger.info("=" * 70)
    logger.info("WORLD BANK POPULATION DATA INGESTION")
    logger.info(f"Mode: {args.source.upper()}")
    logger.info("=" * 70)
    
    try:
        # INGEST
        if args.source == 'csv':
            csv_path = Path(args.csv)
            df = ingest_from_csv(csv_path)
        else:
            df = ingest_from_api()
        
        # VALIDATE
        validate_dataframe(df, args.source)
        
        # PREVIEW
        logger.info("\nData preview:")
        logger.info(f"\n{df.head(3).to_string()}\n")
        
        # SAVE
        output_path = RAW_DIR / OUTPUT_FILENAME
        save_parquet(df, output_path)
        
        # SUCCESS
        logger.info("=" * 70)
        logger.info("✅ INGESTION COMPLETE")
        logger.info(f"   Source: {args.source.upper()}")
        logger.info(f"   Output: {output_path}")
        logger.info(f"   Records: {df.shape[0]:,}")
        logger.info("=" * 70)
        
        print(f"\n✅ Wrote {output_path}")
        print(f"📊 {df.shape[0]:,} rows × {df.shape[1]} columns")
        print(f"🔧 Source: {args.source.upper()}")
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
