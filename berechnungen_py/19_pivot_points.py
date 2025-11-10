"""
Technical Indicator Module: Pivot Points
Calculates Traditional, Fibonacci, and Camarilla pivot points
"""

import pandas as pd
import numpy as np


def calculate_traditional_pivots(high: float, low: float, close: float) -> dict:
    """
    Calculate Traditional Pivot Points

    Args:
        high, low, close: Previous period's high, low, close

    Returns:
        Dict with pivot levels
    """
    pivot = (high + low + close) / 3

    r1 = 2 * pivot - low
    r2 = pivot + (high - low)
    r3 = high + 2 * (pivot - low)

    s1 = 2 * pivot - high
    s2 = pivot - (high - low)
    s3 = low - 2 * (high - pivot)

    return {
        'pivot_traditional': pivot,
        'pivot_traditional_r1': r1,
        'pivot_traditional_r2': r2,
        'pivot_traditional_r3': r3,
        'pivot_traditional_s1': s1,
        'pivot_traditional_s2': s2,
        'pivot_traditional_s3': s3
    }


def calculate_fibonacci_pivots(high: float, low: float, close: float) -> dict:
    """
    Calculate Fibonacci Pivot Points

    Args:
        high, low, close: Previous period's high, low, close

    Returns:
        Dict with Fibonacci pivot levels
    """
    pivot = (high + low + close) / 3
    range_hl = high - low

    r1 = pivot + 0.382 * range_hl
    r2 = pivot + 0.618 * range_hl
    r3 = pivot + 1.000 * range_hl

    s1 = pivot - 0.382 * range_hl
    s2 = pivot - 0.618 * range_hl
    s3 = pivot - 1.000 * range_hl

    return {
        'pivot_fibonacci': pivot,
        'pivot_fibonacci_r1': r1,
        'pivot_fibonacci_r2': r2,
        'pivot_fibonacci_r3': r3,
        'pivot_fibonacci_s1': s1,
        'pivot_fibonacci_s2': s2,
        'pivot_fibonacci_s3': s3
    }


def calculate_camarilla_pivots(high: float, low: float, close: float) -> dict:
    """
    Calculate Camarilla Pivot Points

    Args:
        high, low, close: Previous period's high, low, close

    Returns:
        Dict with Camarilla pivot levels
    """
    range_hl = high - low

    r1 = close + range_hl * 1.1 / 12
    r2 = close + range_hl * 1.1 / 6
    r3 = close + range_hl * 1.1 / 4
    r4 = close + range_hl * 1.1 / 2

    s1 = close - range_hl * 1.1 / 12
    s2 = close - range_hl * 1.1 / 6
    s3 = close - range_hl * 1.1 / 4
    s4 = close - range_hl * 1.1 / 2

    return {
        'pivot_camarilla_r1': r1,
        'pivot_camarilla_r2': r2,
        'pivot_camarilla_r3': r3,
        'pivot_camarilla_r4': r4,
        'pivot_camarilla_s1': s1,
        'pivot_camarilla_s2': s2,
        'pivot_camarilla_s3': s3,
        'pivot_camarilla_s4': s4
    }


def calculate(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate all pivot point types and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'high', 'low', 'close' columns)

    Returns:
        DataFrame with pivot point columns added
    """
    if df.empty or not all(col in df.columns for col in ['high', 'low', 'close']):
        return df

    # Use previous day's data for pivot calculation
    df['prev_high'] = df['high'].shift(1)
    df['prev_low'] = df['low'].shift(1)
    df['prev_close'] = df['close'].shift(1)

    # Calculate pivots for each row
    for idx in df.index:
        if pd.notna(df.loc[idx, 'prev_high']):
            high = df.loc[idx, 'prev_high']
            low = df.loc[idx, 'prev_low']
            close = df.loc[idx, 'prev_close']

            # Traditional pivots
            traditional = calculate_traditional_pivots(high, low, close)
            for key, value in traditional.items():
                df.loc[idx, key] = value

            # Fibonacci pivots
            fibonacci = calculate_fibonacci_pivots(high, low, close)
            for key, value in fibonacci.items():
                df.loc[idx, key] = value

            # Camarilla pivots
            camarilla = calculate_camarilla_pivots(high, low, close)
            for key, value in camarilla.items():
                df.loc[idx, key] = value

    # Calculate distance from current price to nearest pivot
    current_price = df['close']

    # Distance to traditional pivot
    df['pivot_distance_traditional'] = abs(current_price - df['pivot_traditional']) / current_price * 100

    # Identify if price is between support and resistance
    df['pivot_above_traditional'] = current_price > df['pivot_traditional']
    df['pivot_between_r1_r2'] = (current_price >= df['pivot_traditional_r1']) & \
                                  (current_price <= df['pivot_traditional_r2'])
    df['pivot_between_s1_s2'] = (current_price >= df['pivot_traditional_s2']) & \
                                  (current_price <= df['pivot_traditional_s1'])

    # Clean up temporary columns
    df.drop(['prev_high', 'prev_low', 'prev_close'], axis=1, inplace=True)

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    columns = {}

    # Traditional pivots
    columns['pivot_traditional'] = 'DOUBLE PRECISION'
    for level in ['r1', 'r2', 'r3', 's1', 's2', 's3']:
        columns[f'pivot_traditional_{level}'] = 'DOUBLE PRECISION'

    # Fibonacci pivots
    columns['pivot_fibonacci'] = 'DOUBLE PRECISION'
    for level in ['r1', 'r2', 'r3', 's1', 's2', 's3']:
        columns[f'pivot_fibonacci_{level}'] = 'DOUBLE PRECISION'

    # Camarilla pivots
    for level in ['r1', 'r2', 'r3', 'r4', 's1', 's2', 's3', 's4']:
        columns[f'pivot_camarilla_{level}'] = 'DOUBLE PRECISION'

    # Distance and position
    columns['pivot_distance_traditional'] = 'DOUBLE PRECISION'
    columns['pivot_above_traditional'] = 'BOOLEAN'
    columns['pivot_between_r1_r2'] = 'BOOLEAN'
    columns['pivot_between_s1_s2'] = 'BOOLEAN'

    return columns


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'high': [105, 108, 110, 109, 111, 110, 112, 115, 114, 113],
        'low': [95, 98, 100, 99, 101, 100, 102, 105, 104, 103],
        'close': [100, 103, 105, 104, 106, 105, 107, 110, 109, 108]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result)
