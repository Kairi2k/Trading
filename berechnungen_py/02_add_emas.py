"""
Technical Indicator Module: Exponential Moving Averages (EMAs)
Calculates EMAs for periods: 5, 9, 12, 13, 20, 50, 200
"""

import pandas as pd
import numpy as np


def calculate(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate EMAs and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'close' column)

    Returns:
        DataFrame with EMA columns added
    """
    if df.empty or 'close' not in df.columns:
        return df

    periods = [5, 9, 12, 13, 20, 50, 200]

    for period in periods:
        column_name = f'ema_{period}'
        df[column_name] = df['close'].ewm(span=period, adjust=False).mean()

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    periods = [5, 9, 12, 13, 20, 50, 200]
    return {f'ema_{period}': 'DOUBLE PRECISION' for period in periods}


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'close': [100, 102, 101, 105, 107, 106, 108, 110, 109, 111]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result)
