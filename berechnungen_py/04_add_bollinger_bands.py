"""
Technical Indicator Module: Bollinger Bands
Calculates Upper, Middle, Lower bands and band width
"""

import pandas as pd
import numpy as np


def calculate(df: pd.DataFrame, period: int = 20, std_dev: int = 2) -> pd.DataFrame:
    """
    Calculate Bollinger Bands and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'close' column)
        period: Moving average period (default 20)
        std_dev: Number of standard deviations (default 2)

    Returns:
        DataFrame with Bollinger Band columns added
    """
    if df.empty or 'close' not in df.columns:
        return df

    # Calculate middle band (SMA)
    df['bb_middle'] = df['close'].rolling(window=period).mean()

    # Calculate standard deviation
    rolling_std = df['close'].rolling(window=period).std()

    # Calculate upper and lower bands
    df['bb_upper'] = df['bb_middle'] + (rolling_std * std_dev)
    df['bb_lower'] = df['bb_middle'] - (rolling_std * std_dev)

    # Calculate band width (volatility indicator)
    df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_middle']

    # Calculate %B (position within bands)
    df['bb_percent_b'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'bb_upper': 'DOUBLE PRECISION',
        'bb_middle': 'DOUBLE PRECISION',
        'bb_lower': 'DOUBLE PRECISION',
        'bb_width': 'DOUBLE PRECISION',
        'bb_percent_b': 'DOUBLE PRECISION'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'close': [100 + i + np.random.randn() * 2 for i in range(50)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
