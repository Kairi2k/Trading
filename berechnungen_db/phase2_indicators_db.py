"""
Phase 2: Technical Indicators Pipeline with Multiprocessing
Calculates all 19 technical indicator modules in parallel across CPU cores
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import logging
import importlib
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import cpu_count
import db_utils

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/phase2_indicators.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# List of all indicator modules
INDICATOR_MODULES = [
    '02_add_emas',
    '03_add_smas',
    '04_add_bollinger_bands',
    '05_add_rsi',
    '06_add_macd',
    '07_add_stochastic',
    '08_add_atr',
    '09_add_vwap',
    '10_fibonacci_engine',
    '11_regression_channels',
    '12_volume_profile',
    '13_andrews_pitchfork',
    '14_gap_detection',
    '15_support_resistance_clusters',
    '16_chart_patterns',
    '17_weighted_trendlines',
    '18_ichimoku_cloud',
    '19_pivot_points',
    '20_volume_indicators'
]


def load_indicator_module(module_name: str):
    """
    Dynamically load an indicator module

    Args:
        module_name: Name of the module (e.g., '02_add_emas')

    Returns:
        Loaded module
    """
    try:
        module_path = f'berechnungen_py.{module_name}'
        module = importlib.import_module(module_path)
        return module
    except Exception as e:
        logger.error(f"Failed to load module {module_name}: {e}")
        return None


def ensure_indicator_columns(use_local: bool = False):
    """
    Ensure all indicator columns exist in the indicators table

    Args:
        use_local: Use local database
    """
    logger.info("Ensuring all indicator columns exist...")

    all_columns = {}

    for module_name in INDICATOR_MODULES:
        module = load_indicator_module(module_name)
        if module and hasattr(module, 'get_column_definitions'):
            columns = module.get_column_definitions()
            all_columns.update(columns)

    # Add columns to indicators table
    db_utils.add_columns_if_missing('indicators', all_columns, use_local=use_local)

    logger.info(f"Added/verified {len(all_columns)} indicator columns")


def calculate_indicators_for_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate all indicators for a DataFrame

    Args:
        df: DataFrame with OHLCV data

    Returns:
        DataFrame with all indicator columns added
    """
    if df.empty:
        return df

    for module_name in INDICATOR_MODULES:
        try:
            module = load_indicator_module(module_name)
            if module and hasattr(module, 'calculate'):
                df = module.calculate(df)
        except Exception as e:
            logger.error(f"Error in module {module_name}: {e}")
            continue

    return df


def process_single_ticker_timeframe(ticker: str, timeframe: str, use_local: bool = False,
                                    full_recalc: bool = False, lookback_bars: int = 500) -> dict:
    """
    Process indicators for a single ticker/timeframe combination

    Args:
        ticker: Stock ticker symbol
        timeframe: Timeframe
        use_local: Use local database
        full_recalc: Full recalculation vs incremental
        lookback_bars: Number of bars to include for context

    Returns:
        Dict with processing results
    """
    try:
        # Fetch OHLCV data
        df = db_utils.get_ohlcv_data(ticker, timeframe, use_local=use_local)

        if df.empty:
            logger.warning(f"No OHLCV data for {ticker} {timeframe}")
            return {'ticker': ticker, 'timeframe': timeframe, 'status': 'no_data', 'rows': 0}

        # Get last processed timestamp if incremental
        if not full_recalc:
            last_indicator_ts = db_utils.execute_query(
                """
                SELECT MAX(timestamp) FROM indicators
                WHERE ticker = %s AND timeframe = %s
                """,
                (ticker, timeframe),
                use_local=use_local
            )

            if last_indicator_ts and last_indicator_ts[0][0]:
                last_ts = pd.to_datetime(last_indicator_ts[0][0])
                # Include lookback for context
                lookback_ts = df.index[-lookback_bars] if len(df) > lookback_bars else df.index[0]
                df = df[df.index >= min(lookback_ts, last_ts)]

        if len(df) < 50:
            logger.warning(f"Insufficient data for {ticker} {timeframe}: {len(df)} bars")
            return {'ticker': ticker, 'timeframe': timeframe, 'status': 'insufficient_data', 'rows': len(df)}

        # Calculate all indicators
        df = calculate_indicators_for_df(df)

        # Reset index to get timestamp as column
        df_reset = df.reset_index()
        df_reset = df_reset.rename(columns={'index': 'timestamp'})

        # Add ticker and timeframe
        df_reset['ticker'] = ticker
        df_reset['timeframe'] = timeframe

        # Select only columns that exist in indicators table
        existing_cols = db_utils.get_existing_columns('indicators', use_local=use_local)

        # Prepare columns for insert
        cols_to_insert = ['ticker', 'timeframe', 'timestamp']
        for col in df_reset.columns:
            if col in existing_cols and col not in cols_to_insert:
                cols_to_insert.append(col)

        df_insert = df_reset[cols_to_insert]

        # Save to database
        db_utils.df_to_postgres(
            df_insert,
            'indicators',
            use_local=use_local,
            conflict_columns=['ticker', 'timeframe', 'timestamp']
        )

        logger.info(f"Processed {ticker} {timeframe}: {len(df_insert)} rows")

        return {
            'ticker': ticker,
            'timeframe': timeframe,
            'status': 'success',
            'rows': len(df_insert)
        }

    except Exception as e:
        logger.error(f"Error processing {ticker} {timeframe}: {e}")
        return {
            'ticker': ticker,
            'timeframe': timeframe,
            'status': 'error',
            'error': str(e),
            'rows': 0
        }


def worker_process_ticker(args):
    """
    Worker function for multiprocessing

    Args:
        args: Tuple of (ticker, timeframe, use_local, full_recalc)

    Returns:
        Dict with processing results
    """
    ticker, timeframe, use_local, full_recalc = args

    # Initialize connection pool in worker process
    db_utils.init_connection_pool(use_local=use_local)

    result = process_single_ticker_timeframe(ticker, timeframe, use_local, full_recalc)

    # Close connection pool
    db_utils.close_connection_pool(use_local=use_local)

    return result


def run_phase_2(config_file: str = 'config_top10.csv', use_local: bool = False,
                full_recalc: bool = False, workers: int = None):
    """
    Run Phase 2 for all ticker/timeframe combinations with multiprocessing

    Args:
        config_file: CSV file with ticker/timeframe combinations
        use_local: Use local database
        full_recalc: Full recalculation vs incremental
        workers: Number of worker processes (default: CPU count)
    """
    logger.info("=" * 80)
    logger.info("Starting Phase 2: Technical Indicators (Multiprocessing)")
    logger.info("=" * 80)

    # Initialize database and ensure columns
    db_utils.init_connection_pool(use_local=use_local)
    ensure_indicator_columns(use_local=use_local)
    db_utils.close_connection_pool(use_local=use_local)

    # Load configuration
    config_df = pd.read_csv(config_file)
    total_combinations = len(config_df)

    # Determine number of workers
    if workers is None:
        workers = cpu_count()

    logger.info(f"Processing {total_combinations} ticker/timeframe combinations")
    logger.info(f"Mode: {'Full recalculation' if full_recalc else 'Incremental update'}")
    logger.info(f"Workers: {workers} (CPU cores: {cpu_count()})")

    # Prepare arguments for workers
    tasks = [
        (row['ticker'], row['timeframe'], use_local, full_recalc)
        for _, row in config_df.iterrows()
    ]

    # Track progress
    start_time = time.time()
    results = []
    completed = 0

    # Execute with ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=workers) as executor:
        # Submit all tasks
        future_to_task = {executor.submit(worker_process_ticker, task): task for task in tasks}

        # Process completed tasks
        for future in as_completed(future_to_task):
            task = future_to_task[future]
            ticker, timeframe = task[0], task[1]

            try:
                result = future.result()
                results.append(result)
                completed += 1

                # Progress update
                progress = completed / total_combinations * 100
                elapsed = time.time() - start_time
                avg_time = elapsed / completed
                eta = avg_time * (total_combinations - completed)

                logger.info(
                    f"Progress: {progress:.1f}% ({completed}/{total_combinations}) | "
                    f"ETA: {eta/60:.1f} min | {ticker} {timeframe}: {result['status']}"
                )

            except Exception as e:
                logger.error(f"Task failed for {ticker} {timeframe}: {e}")
                results.append({
                    'ticker': ticker,
                    'timeframe': timeframe,
                    'status': 'failed',
                    'error': str(e)
                })
                completed += 1

    # Summary
    total_time = time.time() - start_time
    successful = sum(1 for r in results if r['status'] == 'success')
    failed = sum(1 for r in results if r['status'] in ['error', 'failed'])
    total_rows = sum(r.get('rows', 0) for r in results)

    logger.info("=" * 80)
    logger.info("Phase 2 Complete")
    logger.info(f"Total time: {total_time/60:.1f} minutes ({total_time/3600:.2f} hours)")
    logger.info(f"Successful: {successful}/{total_combinations}")
    logger.info(f"Failed: {failed}/{total_combinations}")
    logger.info(f"Total rows processed: {total_rows:,}")
    logger.info(f"Average time per combination: {total_time/total_combinations:.1f} seconds")
    logger.info("=" * 80)

    # Save results to status file
    results_df = pd.DataFrame(results)
    results_df.to_csv('logs/phase2_results.csv', index=False)
    logger.info("Results saved to logs/phase2_results.csv")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Phase 2: Technical Indicators with Multiprocessing')
    parser.add_argument('--config', default='config_top10.csv', help='Config file path')
    parser.add_argument('--local', action='store_true', help='Use local database')
    parser.add_argument('--full', action='store_true', help='Full recalculation')
    parser.add_argument('--workers', type=int, default=None, help='Number of worker processes')

    args = parser.parse_args()

    run_phase_2(
        config_file=args.config,
        use_local=args.local,
        full_recalc=args.full,
        workers=args.workers
    )
