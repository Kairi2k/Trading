"""
Technical Indicator Module: MACD (Moving Average Convergence Divergence)
Calculates MACD line, signal line, and histogram
"""

import pandas as pd
import numpy as np


def calculate(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """
    Calculate MACD and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'close' column)
        fast: Fast EMA period (default 12)
        slow: Slow EMA period (default 26)
        signal: Signal line period (default 9)

    Returns:
        DataFrame with MACD columns added
    """
    if df.empty or 'close' not in df.columns:
        return df

    # Calculate EMAs
    ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
    ema_slow = df['close'].ewm(span=slow, adjust=False).mean()

    # Calculate MACD line
    df['macd_line'] = ema_fast - ema_slow

    # Calculate signal line
    df['macd_signal'] = df['macd_line'].ewm(span=signal, adjust=False).mean()

    # Calculate histogram
    df['macd_histogram'] = df['macd_line'] - df['macd_signal']

    # Identify bullish/bearish crossovers
    df['macd_bullish'] = (df['macd_line'] > df['macd_signal']) & (df['macd_line'].shift(1) <= df['macd_signal'].shift(1))
    df['macd_bearish'] = (df['macd_line'] < df['macd_signal']) & (df['macd_line'].shift(1) >= df['macd_signal'].shift(1))

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'macd_line': 'DOUBLE PRECISION',
        'macd_signal': 'DOUBLE PRECISION',
        'macd_histogram': 'DOUBLE PRECISION',
        'macd_bullish': 'BOOLEAN',
        'macd_bearish': 'BOOLEAN'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'close': [100 + i + np.random.randn() * 3 for i in range(100)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
