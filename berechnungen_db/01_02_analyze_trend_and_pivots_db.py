"""
Phase 1.2: Trend Analysis and Major Pivot Classification
Analyzes market trends and identifies key structural pivots
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
import logging
import db_utils

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/trend_analysis.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def calculate_trend(df: pd.DataFrame, lookback: int = 50) -> dict:
    """
    Calculate trend using linear regression

    Args:
        df: DataFrame with OHLCV data
        lookback: Number of bars for trend calculation

    Returns:
        Dict with trend information (slope, direction, strength)
    """
    if len(df) < lookback:
        lookback = len(df)

    recent_df = df.tail(lookback)

    # Use close prices for trend calculation
    y = recent_df['close'].values
    X = np.arange(len(y)).reshape(-1, 1)

    # Fit linear regression
    model = LinearRegression()
    model.fit(X, y)

    slope = model.coef_[0]
    r_squared = model.score(X, y)

    # Determine trend direction
    if slope > 0:
        direction = 'uptrend'
    elif slope < 0:
        direction = 'downtrend'
    else:
        direction = 'sideways'

    # Calculate trend strength (0-1 scale)
    strength = r_squared

    return {
        'trend_direction': direction,
        'trend_slope': slope,
        'trend_strength': strength,
        'trend_lookback': lookback
    }


def identify_swing_structure(pivot_df: pd.DataFrame) -> pd.DataFrame:
    """
    Identify swing structure: Higher Highs, Lower Lows, etc.

    Args:
        pivot_df: DataFrame with pivots

    Returns:
        DataFrame with structure columns added
    """
    if len(pivot_df) < 2:
        return pivot_df

    # Separate highs and lows
    highs = pivot_df[pivot_df['pivot_type'] == 'high'].copy()
    lows = pivot_df[pivot_df['pivot_type'] == 'low'].copy()

    # Analyze high structure
    if len(highs) >= 2:
        highs = highs.sort_values('timestamp')
        highs['prev_price'] = highs['price'].shift(1)
        highs['structure'] = 'neutral'
        highs.loc[highs['price'] > highs['prev_price'], 'structure'] = 'higher_high'
        highs.loc[highs['price'] < highs['prev_price'], 'structure'] = 'lower_high'

    # Analyze low structure
    if len(lows) >= 2:
        lows = lows.sort_values('timestamp')
        lows['prev_price'] = lows['price'].shift(1)
        lows['structure'] = 'neutral'
        lows.loc[lows['price'] > lows['prev_price'], 'structure'] = 'higher_low'
        lows.loc[lows['price'] < lows['prev_price'], 'structure'] = 'lower_low'

    # Combine back
    result_df = pd.concat([highs, lows])
    result_df = result_df.sort_values('timestamp')

    return result_df


def calculate_pivot_metrics(df: pd.DataFrame, pivot_df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate additional metrics for pivots

    Args:
        df: OHLCV DataFrame
        pivot_df: Pivots DataFrame

    Returns:
        DataFrame with additional metrics
    """
    if pivot_df.empty:
        return pivot_df

    pivot_df = pivot_df.copy()

    # Calculate volume at pivot
    pivot_df['volume_at_pivot'] = pivot_df['timestamp'].apply(
        lambda ts: df.loc[ts, 'volume'] if ts in df.index else 0
    )

    # Calculate distance from current price
    if not df.empty:
        current_price = df['close'].iloc[-1]
        pivot_df['distance_from_current'] = abs(pivot_df['price'] - current_price) / current_price

    # Calculate time since pivot
    if not df.empty:
        current_time = df.index[-1]
        pivot_df['days_since_pivot'] = (current_time - pivot_df['timestamp']).dt.days

    # Calculate pivot hold time (time to next pivot)
    pivot_df = pivot_df.sort_values('timestamp')
    pivot_df['bars_to_next_pivot'] = pivot_df['timestamp'].diff().shift(-1).dt.days

    return pivot_df


def analyze_support_resistance_levels(pivot_df: pd.DataFrame, tolerance: float = 0.02) -> pd.DataFrame:
    """
    Identify support and resistance clusters

    Args:
        pivot_df: DataFrame with pivots
        tolerance: Price tolerance for clustering (2% default)

    Returns:
        DataFrame with support/resistance levels
    """
    if pivot_df.empty or len(pivot_df) < 3:
        return pd.DataFrame()

    levels = []

    # Group similar price levels
    sorted_pivots = pivot_df.sort_values('price')

    for idx, pivot in sorted_pivots.iterrows():
        price = pivot['price']
        pivot_type = pivot['pivot_type']

        # Find nearby pivots
        nearby = pivot_df[
            (abs(pivot_df['price'] - price) / price <= tolerance) &
            (pivot_df['pivot_type'] == pivot_type)
        ]

        if len(nearby) >= 2:  # At least 2 pivots at similar level
            levels.append({
                'price_level': nearby['price'].mean(),
                'level_type': 'resistance' if pivot_type == 'high' else 'support',
                'touch_count': len(nearby),
                'strength': nearby['strength'].mean(),
                'first_touch': nearby['timestamp'].min(),
                'last_touch': nearby['timestamp'].max()
            })

    if not levels:
        return pd.DataFrame()

    levels_df = pd.DataFrame(levels)

    # Remove duplicates (keep strongest levels)
    levels_df = levels_df.sort_values('strength', ascending=False)
    levels_df = levels_df.drop_duplicates(subset=['price_level', 'level_type'], keep='first')

    return levels_df


def process_ticker_trend_analysis(ticker: str, timeframe: str, use_local: bool = False) -> dict:
    """
    Process trend analysis for a single ticker/timeframe

    Args:
        ticker: Stock ticker symbol
        timeframe: Timeframe
        use_local: Use local database

    Returns:
        Dict with trend analysis results
    """
    logger.info(f"Analyzing trend for {ticker} {timeframe}")

    try:
        # Fetch OHLCV data
        df = db_utils.get_ohlcv_data(ticker, timeframe, use_local=use_local)

        if df.empty:
            logger.warning(f"No OHLCV data for {ticker} {timeframe}")
            return {}

        # Fetch pivots
        pivot_query = """
            SELECT timestamp, pivot_type, price, is_major, strength
            FROM pivots
            WHERE ticker = %s AND timeframe = %s
            ORDER BY timestamp
        """
        pivot_df = db_utils.postgres_to_df(
            pivot_query.replace('%s', f"'{ticker}'").replace('%s', f"'{timeframe}'", 1),
            use_local=use_local
        )

        if pivot_df.empty:
            logger.warning(f"No pivots found for {ticker} {timeframe}")
            return {}

        pivot_df['timestamp'] = pd.to_datetime(pivot_df['timestamp'])

        # Calculate trend
        trend_info = calculate_trend(df, lookback=50)

        # Identify swing structure
        pivot_df = identify_swing_structure(pivot_df)

        # Calculate pivot metrics
        pivot_df = calculate_pivot_metrics(df, pivot_df)

        # Analyze support/resistance levels
        sr_levels = analyze_support_resistance_levels(pivot_df, tolerance=0.02)

        # Prepare data for database
        # Add trend columns to indicators table
        trend_cols = {
            'trend_direction': 'TEXT',
            'trend_slope': 'DOUBLE PRECISION',
            'trend_strength': 'DOUBLE PRECISION',
            'trend_lookback': 'INTEGER'
        }

        db_utils.add_columns_if_missing('indicators', trend_cols, use_local=use_local)

        # Create trend DataFrame for last bar
        if not df.empty:
            last_timestamp = df.index[-1]
            trend_df = pd.DataFrame([{
                'ticker': ticker,
                'timeframe': timeframe,
                'timestamp': last_timestamp,
                **trend_info
            }])

            db_utils.df_to_postgres(
                trend_df,
                'indicators',
                use_local=use_local,
                conflict_columns=['ticker', 'timeframe', 'timestamp']
            )

        # Update pivots with structure information
        if 'structure' in pivot_df.columns:
            # Add structure column to pivots table
            db_utils.add_columns_if_missing(
                'pivots',
                {
                    'structure': 'TEXT',
                    'volume_at_pivot': 'BIGINT',
                    'distance_from_current': 'DOUBLE PRECISION',
                    'days_since_pivot': 'INTEGER'
                },
                use_local=use_local
            )

            # Update pivots
            pivot_update_df = pivot_df[[
                'ticker', 'timeframe', 'timestamp', 'pivot_type',
                'structure', 'volume_at_pivot', 'distance_from_current', 'days_since_pivot'
            ]].copy()

            db_utils.df_to_postgres(
                pivot_update_df,
                'pivots',
                use_local=use_local,
                conflict_columns=['ticker', 'timeframe', 'timestamp', 'pivot_type']
            )

        logger.info(f"Trend analysis complete for {ticker} {timeframe}: {trend_info['trend_direction']}")

        return {
            'ticker': ticker,
            'timeframe': timeframe,
            'trend': trend_info,
            'pivot_count': len(pivot_df),
            'sr_levels': len(sr_levels)
        }

    except Exception as e:
        logger.error(f"Error analyzing trend for {ticker} {timeframe}: {e}")
        return {}


def run_phase_1_2(config_file: str = 'config_top10.csv', use_local: bool = False):
    """
    Run Phase 1.2 for all ticker/timeframe combinations

    Args:
        config_file: CSV file with ticker/timeframe combinations
        use_local: Use local database
    """
    logger.info("=" * 80)
    logger.info("Starting Phase 1.2: Trend Analysis and Major Pivot Classification")
    logger.info("=" * 80)

    # Initialize database
    db_utils.init_connection_pool(use_local=use_local)

    # Load configuration
    config_df = pd.read_csv(config_file)
    total_combinations = len(config_df)

    logger.info(f"Processing {total_combinations} ticker/timeframe combinations")

    results = []
    successful = 0
    failed = 0

    for idx, row in config_df.iterrows():
        ticker = row['ticker']
        timeframe = row['timeframe']

        try:
            result = process_ticker_trend_analysis(ticker, timeframe, use_local=use_local)

            if result:
                results.append(result)
                successful += 1

            # Progress update
            progress = (idx + 1) / total_combinations * 100
            logger.info(f"Progress: {progress:.1f}% ({idx + 1}/{total_combinations})")

        except Exception as e:
            logger.error(f"Failed to process {ticker} {timeframe}: {e}")
            failed += 1

    # Summary
    logger.info("=" * 80)
    logger.info("Phase 1.2 Complete")
    logger.info(f"Successful: {successful}/{total_combinations}")
    logger.info(f"Failed: {failed}/{total_combinations}")
    logger.info("=" * 80)

    db_utils.close_connection_pool(use_local=use_local)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Phase 1.2: Trend Analysis')
    parser.add_argument('--config', default='config_top10.csv', help='Config file path')
    parser.add_argument('--local', action='store_true', help='Use local database')

    args = parser.parse_args()

    run_phase_1_2(
        config_file=args.config,
        use_local=args.local
    )
