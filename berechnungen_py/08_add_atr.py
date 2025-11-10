"""
Technical Indicator Module: Average True Range (ATR)
Calculates ATR and ATR-based stops
"""

import pandas as pd
import numpy as np


def calculate(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """
    Calculate ATR and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'high', 'low', 'close' columns)
        period: ATR period (default 14)

    Returns:
        DataFrame with ATR columns added
    """
    if df.empty or not all(col in df.columns for col in ['high', 'low', 'close']):
        return df

    # Calculate True Range
    df['prev_close'] = df['close'].shift(1)

    df['tr1'] = df['high'] - df['low']
    df['tr2'] = abs(df['high'] - df['prev_close'])
    df['tr3'] = abs(df['low'] - df['prev_close'])

    df['true_range'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)

    # Calculate ATR (EMA of True Range)
    df['atr'] = df['true_range'].ewm(span=period, adjust=False).mean()

    # Calculate ATR as percentage of close
    df['atr_percent'] = (df['atr'] / df['close']) * 100

    # Calculate ATR-based stops (2x ATR)
    df['atr_stop_long'] = df['close'] - (2 * df['atr'])
    df['atr_stop_short'] = df['close'] + (2 * df['atr'])

    # Clean up temporary columns
    df.drop(['prev_close', 'tr1', 'tr2', 'tr3'], axis=1, inplace=True)

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'true_range': 'DOUBLE PRECISION',
        'atr': 'DOUBLE PRECISION',
        'atr_percent': 'DOUBLE PRECISION',
        'atr_stop_long': 'DOUBLE PRECISION',
        'atr_stop_short': 'DOUBLE PRECISION'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'high': [105 + i + np.random.randn() * 3 for i in range(50)],
        'low': [95 + i + np.random.randn() * 3 for i in range(50)],
        'close': [100 + i + np.random.randn() * 3 for i in range(50)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
