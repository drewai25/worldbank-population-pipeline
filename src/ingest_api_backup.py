"""
World Bank Population Data Ingestion Script (JSON API)

Fetches population data (SP.POP.TOTL indicator) from the World Bank API
and saves it as a Parquet file in the raw data layer.

Author: Drew AI
Date: 2026-01-01
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
from requests.exceptions import RequestException, Timeout, HTTPError


# ============================================================================
# CONFIGURATION
# ============================================================================

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
LOGS_DIR = ROOT / "logs"

# World Bank API endpoint for total population (SP.POP.TOTL)
WORLD_BANK_URL = (
    "https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL"
    "?format=json&per_page=20000"
)

# API request configuration
API_TIMEOUT = 60  # seconds
MAX_RETRIES = 3
RETRY_DELAY = 2  # seconds

# Output configuration
OUTPUT_FILENAME = "population_total_raw.parquet"

# Expected schema
EXPECTED_COLUMNS = [
    "country_id",
    "country_name", 
    "country_iso3",
    "year",
    "population_total"
]


# ============================================================================
# LOGGING SETUP
# ============================================================================

def setup_logging() -> logging.Logger:
    """
    Configure logging for the ingestion process.
    
    Returns:
        Configured logger instance
    """
    # Create logs directory if it doesn't exist
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Configure logging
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
# API INTERACTION
# ============================================================================

def fetch_worldbank_population() -> pd.DataFrame:
    """
    Fetch population data from World Bank API with retry logic.
    
    Makes a request to the World Bank API to retrieve total population data
    for all countries. Includes retry logic for transient failures.
    
    Returns:
        DataFrame with cleaned population data
        
    Raises:
        RequestException: If API request fails after all retries
        ValueError: If API response format is invalid
        KeyError: If expected fields are missing from response
    """
    logger.info("=" * 70)
    logger.info("Fetching World Bank Population Data")
    logger.info("=" * 70)
    logger.info(f"API Endpoint: {WORLD_BANK_URL}")
    logger.info(f"Timeout: {API_TIMEOUT}s")
    logger.info(f"Max Retries: {MAX_RETRIES}")
    
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(f"Attempt {attempt}/{MAX_RETRIES}: Making API request...")
            
            response = requests.get(
                WORLD_BANK_URL, 
                timeout=API_TIMEOUT,
                headers={
                    'User-Agent': 'Fellowship-Practice-Pipeline/1.0',
                    'Accept': 'application/json'
                }
            )
            
            # Raise exception for bad status codes (4xx, 5xx)
            response.raise_for_status()
            
            logger.info(f"✓ API request successful (Status: {response.status_code})")
            
            # Parse JSON response
            try:
                payload = response.json()
            except ValueError as e:
                raise ValueError(f"Invalid JSON response from API: {e}")
            
            # Validate response structure
            if not isinstance(payload, list) or len(payload) < 2:
                raise ValueError(
                    f"Unexpected API response structure. "
                    f"Expected list with 2+ elements, got: {type(payload)}"
                )
            
            # Extract data rows (payload[0] is metadata, payload[1] is data)
            rows = payload[1]
            
            if not isinstance(rows, list):
                raise ValueError(
                    f"Expected data rows to be a list, got: {type(rows)}"
                )
            
            if not rows:
                raise ValueError("API returned empty data set")
            
            logger.info(f"✓ Received {len(rows):,} data records")
            
            # Convert to DataFrame
            df = pd.json_normalize(rows)
            logger.info(f"✓ Normalized to DataFrame with {df.shape[1]} columns")
            
            # Clean and standardize the schema
            df_cleaned = _clean_worldbank_data(df)
            
            return df_cleaned
            
        except Timeout:
            logger.warning(f"✗ Attempt {attempt} timed out after {API_TIMEOUT}s")
            if attempt == MAX_RETRIES:
                raise RequestException(
                    f"API request timed out after {MAX_RETRIES} attempts"
                )
            logger.info(f"Retrying in {RETRY_DELAY}s...")
            import time
            time.sleep(RETRY_DELAY)
            
        except HTTPError as e:
            logger.error(f"✗ HTTP Error: {e}")
            if attempt == MAX_RETRIES:
                raise
            logger.info(f"Retrying in {RETRY_DELAY}s...")
            import time
            time.sleep(RETRY_DELAY)
            
        except RequestException as e:
            logger.error(f"✗ Request failed: {e}")
            if attempt == MAX_RETRIES:
                raise
            logger.info(f"Retrying in {RETRY_DELAY}s...")
            import time
            time.sleep(RETRY_DELAY)
    
    # Should never reach here, but for type safety
    raise RequestException("Failed to fetch data after all retries")


def _clean_worldbank_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean and standardize World Bank API data.
    
    Args:
        df: Raw DataFrame from API
        
    Returns:
        Cleaned DataFrame with standardized schema
        
    Raises:
        KeyError: If expected columns are missing
    """
    logger.info("Cleaning and standardizing data schema...")
    
    # Define column mapping
    column_mapping = {
        "country.id": "country_id",
        "country.value": "country_name",
        "countryiso3code": "country_iso3",
        "date": "year",
        "value": "population_total",
    }
    
    # Check that all source columns exist
    missing_cols = [col for col in column_mapping.keys() if col not in df.columns]
    if missing_cols:
        logger.warning(f"Missing expected columns: {missing_cols}")
        logger.info(f"Available columns: {list(df.columns)}")
        raise KeyError(f"Required columns missing from API response: {missing_cols}")
    
    # Rename columns
    df = df.rename(columns=column_mapping)
    
    # Select only the columns we need
    df = df[EXPECTED_COLUMNS]
    
    logger.info(f"✓ Selected {len(EXPECTED_COLUMNS)} columns")
    
    # Convert data types
    logger.info("Converting data types...")
    
    # Year: convert to integer (handle non-numeric gracefully)
    original_year_count = len(df)
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    year_nulls = df["year"].isna().sum()
    if year_nulls > 0:
        logger.warning(f"Found {year_nulls} records with invalid year values")
    
    # Population: convert to numeric (handle non-numeric gracefully)
    df["population_total"] = pd.to_numeric(df["population_total"], errors="coerce")
    pop_nulls = df["population_total"].isna().sum()
    if pop_nulls > 0:
        logger.info(f"Found {pop_nulls} records with missing population values")
    
    logger.info("✓ Data types converted successfully")
    
    return df


# ============================================================================
# DATA VALIDATION
# ============================================================================

def validate_dataframe(df: pd.DataFrame) -> None:
    """
    Validate the fetched and cleaned DataFrame.
    
    Args:
        df: DataFrame to validate
        
    Raises:
        ValueError: If validation fails
    """
    logger.info("Validating DataFrame...")
    
    # Check if empty
    if df.empty:
        raise ValueError("DataFrame is empty after processing")
    
    # Check minimum size
    if df.shape[0] < 100:
        logger.warning(
            f"DataFrame has only {df.shape[0]} rows - "
            f"expected more for global population data"
        )
    
    # Check schema
    if list(df.columns) != EXPECTED_COLUMNS:
        raise ValueError(
            f"Schema mismatch. Expected: {EXPECTED_COLUMNS}, "
            f"Got: {list(df.columns)}"
        )
    
    # Check for completely null columns
    null_cols = df.columns[df.isna().all()].tolist()
    if null_cols:
        raise ValueError(f"Columns are entirely null: {null_cols}")
    
    # Data quality metrics
    total_rows = len(df)
    null_population = df["population_total"].isna().sum()
    null_year = df["year"].isna().sum()
    
    logger.info("=" * 70)
    logger.info("Data Quality Metrics:")
    logger.info(f"  Total records: {total_rows:,}")
    logger.info(f"  Records with population data: {total_rows - null_population:,} ({100*(total_rows-null_population)/total_rows:.1f}%)")
    logger.info(f"  Records with valid year: {total_rows - null_year:,} ({100*(total_rows-null_year)/total_rows:.1f}%)")
    logger.info(f"  Unique countries: {df['country_id'].nunique():,}")
    logger.info(f"  Year range: {df['year'].min()} - {df['year'].max()}")
    logger.info("=" * 70)
    
    logger.info("✓ DataFrame validation passed")


# ============================================================================
# FILE OPERATIONS
# ============================================================================

def save_parquet_safely(df: pd.DataFrame, output_path: Path) -> None:
    """
    Save DataFrame to Parquet with compression and error handling.
    
    Args:
        df: DataFrame to save
        output_path: Path where Parquet file will be saved
        
    Raises:
        IOError: If saving fails
    """
    logger.info(f"Saving data to: {output_path}")
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        # Save with snappy compression
        df.to_parquet(
            output_path,
            index=False,
            compression='snappy',
            engine='pyarrow'
        )
        
        # Get file size
        file_size_mb = output_path.stat().st_size / (1024 * 1024)
        
        logger.info(f"✓ Saved Parquet file successfully")
        logger.info(f"  Location: {output_path}")
        logger.info(f"  Size: {file_size_mb:.2f} MB")
        logger.info(f"  Rows: {df.shape[0]:,}")
        logger.info(f"  Columns: {df.shape[1]}")
        
    except Exception as e:
        logger.error(f"Failed to save Parquet file: {type(e).__name__}: {e}")
        
        # Clean up partial file if it exists
        if output_path.exists():
            output_path.unlink()
            logger.info("Cleaned up partial output file")
        
        raise IOError(f"Could not save Parquet file: {e}")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main() -> None:
    """
    Main execution function for World Bank data ingestion.
    
    Process:
    1. Fetch data from World Bank API
    2. Clean and validate data
    3. Save to Parquet format
    
    Exits with status code 1 on failure.
    """
    logger.info("=" * 70)
    logger.info("WORLD BANK POPULATION DATA INGESTION")
    logger.info("=" * 70)
    
    try:
        # Step 1: Fetch data from API
        logger.info("Step 1: Fetching data from World Bank API...")
        df = fetch_worldbank_population()
        
        # Step 2: Validate data
        logger.info("\nStep 2: Validating data quality...")
        validate_dataframe(df)
        
        # Step 3: Display sample
        logger.info("\nStep 3: Data preview (first 3 rows):")
        logger.info(f"\n{df.head(3).to_string()}\n")
        
        # Step 4: Save to Parquet
        logger.info("Step 4: Saving to Parquet format...")
        output_path = RAW_DIR / OUTPUT_FILENAME
        save_parquet_safely(df, output_path)
        
        # Success summary
        logger.info("\n" + "=" * 70)
        logger.info("✅ INGESTION COMPLETE")
        logger.info(f"   Output: {output_path}")
        logger.info(f"   Records: {df.shape[0]:,}")
        logger.info(f"   Time period: {df['year'].min()} - {df['year'].max()}")
        logger.info("=" * 70)
        
        # Print to console for visibility (in addition to logging)
        print(f"\n✅ Wrote {output_path}")
        print(f"📊 Shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
        print("\n📋 Preview:")
        print(df.head(3))
        
    except RequestException as e:
        logger.error(f"❌ API request failed: {e}")
        logger.error("Check your internet connection and API availability")
        sys.exit(1)
        
    except ValueError as e:
        logger.error(f"❌ Data validation failed: {e}")
        sys.exit(1)
        
    except KeyError as e:
        logger.error(f"❌ Schema error: {e}")
        logger.error("API response structure may have changed")
        sys.exit(1)
        
    except IOError as e:
        logger.error(f"❌ File operation failed: {e}")
        sys.exit(1)
        
    except Exception as e:
        logger.error(f"❌ Unexpected error: {type(e).__name__}: {e}")
        logger.exception("Full traceback:")
        sys.exit(1)


if __name__ == "__main__":
    main()
