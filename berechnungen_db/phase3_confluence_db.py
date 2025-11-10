"""
Phase 3: Confluence Analysis
Analyzes confluence of multiple technical indicators to identify high-probability setups
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import logging
import db_utils

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/phase3_confluence.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def calculate_trend_confluence(row: pd.Series) -> dict:
    """
    Calculate trend confluence score based on multiple indicators

    Args:
        row: DataFrame row with indicator values

    Returns:
        Dict with trend confluence metrics
    """
    bullish_signals = 0
    bearish_signals = 0
    total_signals = 0

    # EMA alignment (5, 9, 13, 20, 50)
    emas = ['ema_5', 'ema_9', 'ema_13', 'ema_20', 'ema_50']
    if all(col in row.index for col in emas):
        if all(pd.notna(row[col]) for col in emas):
            # Bullish: shorter EMAs > longer EMAs
            if row['ema_5'] > row['ema_9'] > row['ema_13'] > row['ema_20'] > row['ema_50']:
                bullish_signals += 2
                total_signals += 2
            # Bearish: shorter EMAs < longer EMAs
            elif row['ema_5'] < row['ema_9'] < row['ema_13'] < row['ema_20'] < row['ema_50']:
                bearish_signals += 2
                total_signals += 2
            else:
                total_signals += 2

    # Trend direction from Phase 1.2
    if 'trend_direction' in row.index and pd.notna(row['trend_direction']):
        if row['trend_direction'] == 'uptrend':
            bullish_signals += 1
        elif row['trend_direction'] == 'downtrend':
            bearish_signals += 1
        total_signals += 1

    # MACD
    if 'macd_line' in row.index and 'macd_signal' in row.index:
        if pd.notna(row['macd_line']) and pd.notna(row['macd_signal']):
            if row['macd_line'] > row['macd_signal']:
                bullish_signals += 1
            else:
                bearish_signals += 1
            total_signals += 1

    # Regression line
    if 'regression_slope' in row.index and pd.notna(row['regression_slope']):
        if row['regression_slope'] > 0:
            bullish_signals += 1
        else:
            bearish_signals += 1
        total_signals += 1

    # Calculate trend score
    if total_signals > 0:
        trend_score = (bullish_signals - bearish_signals) / total_signals * 100
    else:
        trend_score = 0

    return {
        'trend_bullish_signals': bullish_signals,
        'trend_bearish_signals': bearish_signals,
        'trend_total_signals': total_signals,
        'trend_confluence_score': trend_score
    }


def calculate_momentum_confluence(row: pd.Series) -> dict:
    """
    Calculate momentum confluence score

    Args:
        row: DataFrame row with indicator values

    Returns:
        Dict with momentum confluence metrics
    """
    bullish_signals = 0
    bearish_signals = 0
    total_signals = 0

    # RSI
    if 'rsi' in row.index and pd.notna(row['rsi']):
        if row['rsi'] > 50:
            bullish_signals += 1
        else:
            bearish_signals += 1
        total_signals += 1

        # RSI overbought/oversold
        if 'rsi_overbought' in row.index and row['rsi_overbought']:
            bearish_signals += 1
            total_signals += 1
        elif 'rsi_oversold' in row.index and row['rsi_oversold']:
            bullish_signals += 1
            total_signals += 1

    # Stochastic
    if 'stoch_k' in row.index and pd.notna(row['stoch_k']):
        if row['stoch_k'] > 50:
            bullish_signals += 1
        else:
            bearish_signals += 1
        total_signals += 1

    # MACD histogram
    if 'macd_histogram' in row.index and pd.notna(row['macd_histogram']):
        if row['macd_histogram'] > 0:
            bullish_signals += 1
        else:
            bearish_signals += 1
        total_signals += 1

    # Volume trend (OBV)
    if 'obv_trend' in row.index and pd.notna(row['obv_trend']):
        if row['obv_trend']:
            bullish_signals += 1
        else:
            bearish_signals += 1
        total_signals += 1

    # Calculate momentum score
    if total_signals > 0:
        momentum_score = (bullish_signals - bearish_signals) / total_signals * 100
    else:
        momentum_score = 0

    return {
        'momentum_bullish_signals': bullish_signals,
        'momentum_bearish_signals': bearish_signals,
        'momentum_total_signals': total_signals,
        'momentum_confluence_score': momentum_score
    }


def calculate_support_resistance_confluence(row: pd.Series) -> dict:
    """
    Calculate support/resistance confluence

    Args:
        row: DataFrame row with indicator values

    Returns:
        Dict with S/R confluence metrics
    """
    confluence_count = 0

    # Check proximity to various levels
    if 'close' in row.index:
        current_price = row['close']
        proximity_threshold = 0.02  # 2%

        # Fibonacci levels
        fib_levels = ['fib_ret_0.382', 'fib_ret_0.5', 'fib_ret_0.618']
        for level in fib_levels:
            if level in row.index and pd.notna(row[level]):
                distance = abs(current_price - row[level]) / current_price
                if distance < proximity_threshold:
                    confluence_count += 1

        # Pivot points
        pivot_levels = ['pivot_traditional', 'pivot_traditional_r1', 'pivot_traditional_s1']
        for level in pivot_levels:
            if level in row.index and pd.notna(row[level]):
                distance = abs(current_price - row[level]) / current_price
                if distance < proximity_threshold:
                    confluence_count += 1

        # Support/Resistance levels
        sr_levels = ['support_level_1', 'resistance_level_1']
        for level in sr_levels:
            if level in row.index and pd.notna(row[level]):
                distance = abs(current_price - row[level]) / current_price
                if distance < proximity_threshold:
                    confluence_count += 1

        # VWAP
        if 'vwap' in row.index and pd.notna(row['vwap']):
            distance = abs(current_price - row['vwap']) / current_price
            if distance < proximity_threshold:
                confluence_count += 1

        # EMAs
        key_emas = ['ema_20', 'ema_50', 'ema_200']
        for ema in key_emas:
            if ema in row.index and pd.notna(row[ema]):
                distance = abs(current_price - row[ema]) / current_price
                if distance < proximity_threshold:
                    confluence_count += 1

    return {
        'sr_confluence_count': confluence_count,
        'sr_high_confluence': confluence_count >= 3
    }


def calculate_pattern_confluence(row: pd.Series) -> dict:
    """
    Calculate pattern confluence

    Args:
        row: DataFrame row with indicator values

    Returns:
        Dict with pattern confluence metrics
    """
    pattern_count = 0

    # Chart patterns
    if 'pattern_count' in row.index and pd.notna(row['pattern_count']):
        pattern_count += row['pattern_count']

    # Bollinger Band squeeze
    if 'bb_width' in row.index and pd.notna(row['bb_width']):
        if row['bb_width'] < 0.05:  # Narrow bands indicate squeeze
            pattern_count += 1

    # Ichimoku cloud
    if 'ichimoku_cloud_bullish' in row.index and pd.notna(row['ichimoku_cloud_bullish']):
        if row['ichimoku_cloud_bullish']:
            pattern_count += 1

    return {
        'pattern_confluence_count': pattern_count,
        'pattern_high_confluence': pattern_count >= 2
    }


def calculate_overall_confluence(row: pd.Series) -> dict:
    """
    Calculate overall confluence score combining all factors

    Args:
        row: DataFrame row with all indicator values

    Returns:
        Dict with overall confluence metrics
    """
    # Get individual confluence scores
    trend = calculate_trend_confluence(row)
    momentum = calculate_momentum_confluence(row)
    sr = calculate_support_resistance_confluence(row)
    pattern = calculate_pattern_confluence(row)

    # Calculate overall score
    overall_score = (
        trend['trend_confluence_score'] * 0.35 +
        momentum['momentum_confluence_score'] * 0.35 +
        sr['sr_confluence_count'] * 5 +  # Each S/R level adds 5 points
        pattern['pattern_confluence_count'] * 5  # Each pattern adds 5 points
    )

    # Classify setup quality
    if overall_score > 60:
        setup_quality = 'excellent'
    elif overall_score > 40:
        setup_quality = 'good'
    elif overall_score > 20:
        setup_quality = 'moderate'
    elif overall_score > -20:
        setup_quality = 'neutral'
    elif overall_score > -40:
        setup_quality = 'poor'
    else:
        setup_quality = 'very_poor'

    # Determine direction
    if trend['trend_confluence_score'] > 30:
        direction = 'bullish'
    elif trend['trend_confluence_score'] < -30:
        direction = 'bearish'
    else:
        direction = 'neutral'

    return {
        **trend,
        **momentum,
        **sr,
        **pattern,
        'overall_confluence_score': overall_score,
        'setup_quality': setup_quality,
        'setup_direction': direction
    }


def process_ticker_confluence(ticker: str, timeframe: str, use_local: bool = False):
    """
    Process confluence analysis for a single ticker/timeframe

    Args:
        ticker: Stock ticker symbol
        timeframe: Timeframe
        use_local: Use local database

    Returns:
        Number of rows processed
    """
    logger.info(f"Analyzing confluence for {ticker} {timeframe}")

    try:
        # Fetch all indicator data
        query = f"""
            SELECT * FROM indicators
            WHERE ticker = '{ticker}' AND timeframe = '{timeframe}'
            ORDER BY timestamp
        """

        df = db_utils.postgres_to_df(query, use_local=use_local)

        if df.empty:
            logger.warning(f"No indicator data for {ticker} {timeframe}")
            return 0

        # Calculate confluence for each row
        confluence_results = df.apply(calculate_overall_confluence, axis=1, result_type='expand')

        # Combine with original data
        for col in confluence_results.columns:
            df[col] = confluence_results[col]

        # Prepare columns for database
        confluence_cols = {
            'trend_bullish_signals': 'INTEGER',
            'trend_bearish_signals': 'INTEGER',
            'trend_total_signals': 'INTEGER',
            'trend_confluence_score': 'DOUBLE PRECISION',
            'momentum_bullish_signals': 'INTEGER',
            'momentum_bearish_signals': 'INTEGER',
            'momentum_total_signals': 'INTEGER',
            'momentum_confluence_score': 'DOUBLE PRECISION',
            'sr_confluence_count': 'INTEGER',
            'sr_high_confluence': 'BOOLEAN',
            'pattern_confluence_count': 'INTEGER',
            'pattern_high_confluence': 'BOOLEAN',
            'overall_confluence_score': 'DOUBLE PRECISION',
            'setup_quality': 'TEXT',
            'setup_direction': 'TEXT'
        }

        # Add columns if missing
        db_utils.add_columns_if_missing('indicators', confluence_cols, use_local=use_local)

        # Select columns to update
        update_cols = ['ticker', 'timeframe', 'timestamp'] + list(confluence_cols.keys())
        df_update = df[update_cols]

        # Update database
        db_utils.df_to_postgres(
            df_update,
            'indicators',
            use_local=use_local,
            conflict_columns=['ticker', 'timeframe', 'timestamp']
        )

        logger.info(f"Confluence analysis complete for {ticker} {timeframe}: {len(df)} rows")

        return len(df)

    except Exception as e:
        logger.error(f"Error analyzing confluence for {ticker} {timeframe}: {e}")
        return 0


def run_phase_3(config_file: str = 'config_top10.csv', use_local: bool = False):
    """
    Run Phase 3 for all ticker/timeframe combinations

    Args:
        config_file: CSV file with ticker/timeframe combinations
        use_local: Use local database
    """
    logger.info("=" * 80)
    logger.info("Starting Phase 3: Confluence Analysis")
    logger.info("=" * 80)

    # Initialize database
    db_utils.init_connection_pool(use_local=use_local)

    # Load configuration
    config_df = pd.read_csv(config_file)
    total_combinations = len(config_df)

    logger.info(f"Processing {total_combinations} ticker/timeframe combinations")

    total_rows = 0
    successful = 0
    failed = 0

    for idx, row in config_df.iterrows():
        ticker = row['ticker']
        timeframe = row['timeframe']

        try:
            rows = process_ticker_confluence(ticker, timeframe, use_local=use_local)
            total_rows += rows
            successful += 1

            # Progress update
            progress = (idx + 1) / total_combinations * 100
            logger.info(f"Progress: {progress:.1f}% ({idx + 1}/{total_combinations})")

        except Exception as e:
            logger.error(f"Failed to process {ticker} {timeframe}: {e}")
            failed += 1

    # Summary
    logger.info("=" * 80)
    logger.info("Phase 3 Complete")
    logger.info(f"Total rows processed: {total_rows:,}")
    logger.info(f"Successful: {successful}/{total_combinations}")
    logger.info(f"Failed: {failed}/{total_combinations}")
    logger.info("=" * 80)

    db_utils.close_connection_pool(use_local=use_local)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Phase 3: Confluence Analysis')
    parser.add_argument('--config', default='config_top10.csv', help='Config file path')
    parser.add_argument('--local', action='store_true', help='Use local database')

    args = parser.parse_args()

    run_phase_3(
        config_file=args.config,
        use_local=args.local
    )
