"""
Phase 1.1: Pivot Detection using scipy.signal.find_peaks
Identifies swing highs and swing lows in price data
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
from scipy.signal import find_peaks
import logging
from typing import Tuple
import db_utils

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/pivot_detection.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def find_swing_pivots(df: pd.DataFrame, distance: int = 5, prominence: float = 0.02) -> pd.DataFrame:
    """
    Find swing highs and swing lows using scipy.signal.find_peaks

    Args:
        df: DataFrame with OHLCV data (must have 'high', 'low', 'close' columns)
        distance: Minimum number of bars between pivots
        prominence: Minimum prominence as percentage of price

    Returns:
        DataFrame with pivot information
    """
    if df.empty or len(df) < distance * 2:
        logger.warning("DataFrame too small for pivot detection")
        return pd.DataFrame()

    pivots = []

    # Find swing highs
    high_prices = df['high'].values
    avg_price = np.mean(high_prices)
    prominence_abs = avg_price * prominence

    peaks_high, properties_high = find_peaks(
        high_prices,
        distance=distance,
        prominence=prominence_abs
    )

    for idx in peaks_high:
        if idx < len(df):
            pivots.append({
                'timestamp': df.index[idx],
                'pivot_type': 'high',
                'price': df['high'].iloc[idx],
                'strength': properties_high['prominences'][np.where(peaks_high == idx)[0][0]]
            })

    # Find swing lows (invert the data)
    low_prices = df['low'].values
    peaks_low, properties_low = find_peaks(
        -low_prices,
        distance=distance,
        prominence=prominence_abs
    )

    for idx in peaks_low:
        if idx < len(df):
            pivots.append({
                'timestamp': df.index[idx],
                'pivot_type': 'low',
                'price': df['low'].iloc[idx],
                'strength': properties_low['prominences'][np.where(peaks_low == idx)[0][0]]
            })

    if not pivots:
        return pd.DataFrame()

    pivot_df = pd.DataFrame(pivots)
    pivot_df = pivot_df.sort_values('timestamp')

    return pivot_df


def identify_major_pivots(pivot_df: pd.DataFrame, top_percentile: int = 75) -> pd.DataFrame:
    """
    Identify major pivots based on strength percentile

    Args:
        pivot_df: DataFrame with pivots
        top_percentile: Percentile threshold for major pivots (default 75%)

    Returns:
        DataFrame with is_major column added
    """
    if pivot_df.empty:
        return pivot_df

    # Calculate strength threshold
    strength_threshold = np.percentile(pivot_df['strength'], top_percentile)

    # Mark major pivots
    pivot_df['is_major'] = pivot_df['strength'] >= strength_threshold

    return pivot_df


def process_ticker_pivots(ticker: str, timeframe: str, use_local: bool = False,
                         full_recalc: bool = False) -> int:
    """
    Process pivot detection for a single ticker/timeframe

    Args:
        ticker: Stock ticker symbol
        timeframe: Timeframe (1mo, 1wk, 1d, 4h, 1h)
        use_local: Use local database
        full_recalc: If True, recalculate all pivots; if False, only new data

    Returns:
        Number of pivots found
    """
    logger.info(f"Processing pivots for {ticker} {timeframe}")

    try:
        # Fetch OHLCV data
        df = db_utils.get_ohlcv_data(ticker, timeframe, use_local=use_local)

        if df.empty:
            logger.warning(f"No OHLCV data found for {ticker} {timeframe}")
            return 0

        # Get last processed timestamp if incremental
        if not full_recalc:
            last_pivot_ts = db_utils.execute_query(
                """
                SELECT MAX(timestamp) FROM pivots
                WHERE ticker = %s AND timeframe = %s
                """,
                (ticker, timeframe),
                use_local=use_local
            )

            if last_pivot_ts and last_pivot_ts[0][0]:
                last_ts = pd.to_datetime(last_pivot_ts[0][0])
                # Add lookback period for context
                lookback_bars = 500
                lookback_ts = df.index[-lookback_bars] if len(df) > lookback_bars else df.index[0]
                df = df[df.index >= min(lookback_ts, last_ts)]

        if len(df) < 20:
            logger.warning(f"Insufficient data for pivot detection: {len(df)} bars")
            return 0

        # Adjust parameters based on timeframe
        distance_map = {
            '1mo': 3,
            '1wk': 4,
            '1d': 5,
            '4h': 6,
            '1h': 8
        }
        distance = distance_map.get(timeframe, 5)

        # Find pivots
        pivot_df = find_swing_pivots(df, distance=distance, prominence=0.02)

        if pivot_df.empty:
            logger.info(f"No pivots found for {ticker} {timeframe}")
            return 0

        # Identify major pivots
        pivot_df = identify_major_pivots(pivot_df, top_percentile=75)

        # Add ticker and timeframe
        pivot_df['ticker'] = ticker
        pivot_df['timeframe'] = timeframe

        # Reorder columns
        pivot_df = pivot_df[['ticker', 'timeframe', 'timestamp', 'pivot_type', 'price', 'is_major', 'strength']]

        # Save to database
        db_utils.df_to_postgres(
            pivot_df,
            'pivots',
            use_local=use_local,
            conflict_columns=['ticker', 'timeframe', 'timestamp', 'pivot_type']
        )

        logger.info(f"Found {len(pivot_df)} pivots for {ticker} {timeframe} "
                   f"({pivot_df['is_major'].sum()} major)")

        return len(pivot_df)

    except Exception as e:
        logger.error(f"Error processing pivots for {ticker} {timeframe}: {e}")
        return 0


def run_phase_1_1(config_file: str = 'config_top10.csv', use_local: bool = False,
                  full_recalc: bool = False):
    """
    Run Phase 1.1 for all ticker/timeframe combinations

    Args:
        config_file: CSV file with ticker/timeframe combinations
        use_local: Use local database
        full_recalc: Full recalculation vs incremental
    """
    logger.info("=" * 80)
    logger.info("Starting Phase 1.1: Pivot Detection")
    logger.info("=" * 80)

    # Initialize database
    db_utils.init_connection_pool(use_local=use_local)
    db_utils.create_tables(use_local=use_local)

    # Load configuration
    config_df = pd.read_csv(config_file)
    total_combinations = len(config_df)

    logger.info(f"Processing {total_combinations} ticker/timeframe combinations")
    logger.info(f"Mode: {'Full recalculation' if full_recalc else 'Incremental update'}")

    total_pivots = 0
    successful = 0
    failed = 0

    for idx, row in config_df.iterrows():
        ticker = row['ticker']
        timeframe = row['timeframe']

        try:
            pivot_count = process_ticker_pivots(
                ticker, timeframe,
                use_local=use_local,
                full_recalc=full_recalc
            )
            total_pivots += pivot_count
            successful += 1

            # Progress update
            progress = (idx + 1) / total_combinations * 100
            logger.info(f"Progress: {progress:.1f}% ({idx + 1}/{total_combinations})")

        except Exception as e:
            logger.error(f"Failed to process {ticker} {timeframe}: {e}")
            failed += 1

    # Summary
    logger.info("=" * 80)
    logger.info("Phase 1.1 Complete")
    logger.info(f"Total pivots found: {total_pivots}")
    logger.info(f"Successful: {successful}/{total_combinations}")
    logger.info(f"Failed: {failed}/{total_combinations}")
    logger.info("=" * 80)

    db_utils.close_connection_pool(use_local=use_local)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Phase 1.1: Pivot Detection')
    parser.add_argument('--config', default='config_top10.csv', help='Config file path')
    parser.add_argument('--local', action='store_true', help='Use local database')
    parser.add_argument('--full', action='store_true', help='Full recalculation')

    args = parser.parse_args()

    run_phase_1_1(
        config_file=args.config,
        use_local=args.local,
        full_recalc=args.full
    )
