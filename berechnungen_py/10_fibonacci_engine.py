"""
Technical Indicator Module: Fibonacci Engine
Calculates Fibonacci Retracements and Extensions based on pivots
"""

import pandas as pd
import numpy as np


# Fibonacci levels
FIB_RETRACEMENT_LEVELS = [0.236, 0.382, 0.5, 0.618, 0.786]
FIB_EXTENSION_LEVELS = [1.272, 1.414, 1.618, 2.0, 2.618]


def calculate_fibonacci_retracements(high: float, low: float) -> dict:
    """
    Calculate Fibonacci retracement levels

    Args:
        high: Swing high price
        low: Swing low price

    Returns:
        Dict with retracement levels
    """
    diff = high - low

    levels = {}
    for level in FIB_RETRACEMENT_LEVELS:
        levels[f'fib_ret_{level}'] = high - (diff * level)

    return levels


def calculate_fibonacci_extensions(high: float, low: float, start: float) -> dict:
    """
    Calculate Fibonacci extension levels

    Args:
        high: Swing high price
        low: Swing low price
        start: Starting price point

    Returns:
        Dict with extension levels
    """
    diff = high - low

    levels = {}
    for level in FIB_EXTENSION_LEVELS:
        levels[f'fib_ext_{level}'] = start + (diff * level)

    return levels


def calculate(df: pd.DataFrame, lookback: int = 100) -> pd.DataFrame:
    """
    Calculate Fibonacci levels and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'high', 'low', 'close' columns)
        lookback: Number of bars to look back for swing points (default 100)

    Returns:
        DataFrame with Fibonacci level columns added
    """
    if df.empty or not all(col in df.columns for col in ['high', 'low', 'close']):
        return df

    if len(df) < lookback:
        lookback = len(df)

    # Find recent swing high and low
    recent_data = df.tail(lookback)

    swing_high = recent_data['high'].max()
    swing_low = recent_data['low'].min()

    # Get indices of swing points
    swing_high_idx = recent_data['high'].idxmax()
    swing_low_idx = recent_data['low'].idxmin()

    # Calculate retracements
    fib_ret = calculate_fibonacci_retracements(swing_high, swing_low)

    for level_name, level_value in fib_ret.items():
        df[level_name] = level_value

    # Calculate extensions (from recent swing low)
    fib_ext = calculate_fibonacci_extensions(swing_high, swing_low, swing_low)

    for level_name, level_value in fib_ext.items():
        df[level_name] = level_value

    # Calculate distance from current price to key Fibonacci levels
    current_price = df['close'].iloc[-1]

    df['fib_ret_0618_distance'] = abs(current_price - fib_ret.get('fib_ret_0.618', 0)) / current_price * 100
    df['fib_ret_05_distance'] = abs(current_price - fib_ret.get('fib_ret_0.5', 0)) / current_price * 100
    df['fib_ret_0382_distance'] = abs(current_price - fib_ret.get('fib_ret_0.382', 0)) / current_price * 100

    # Store swing high/low for reference
    df['fib_swing_high'] = swing_high
    df['fib_swing_low'] = swing_low

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    columns = {}

    # Retracement levels
    for level in FIB_RETRACEMENT_LEVELS:
        columns[f'fib_ret_{level}'] = 'DOUBLE PRECISION'

    # Extension levels
    for level in FIB_EXTENSION_LEVELS:
        columns[f'fib_ext_{level}'] = 'DOUBLE PRECISION'

    # Distance calculations
    columns['fib_ret_0618_distance'] = 'DOUBLE PRECISION'
    columns['fib_ret_05_distance'] = 'DOUBLE PRECISION'
    columns['fib_ret_0382_distance'] = 'DOUBLE PRECISION'

    # Swing points
    columns['fib_swing_high'] = 'DOUBLE PRECISION'
    columns['fib_swing_low'] = 'DOUBLE PRECISION'

    return columns


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'high': [105 + i + np.random.randn() * 5 for i in range(150)],
        'low': [95 + i + np.random.randn() * 5 for i in range(150)],
        'close': [100 + i + np.random.randn() * 5 for i in range(150)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
