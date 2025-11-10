"""
Technical Indicator Module: VWAP (Volume Weighted Average Price)
Calculates VWAP anchored to pivots and daily VWAP
"""

import pandas as pd
import numpy as np


def calculate(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate VWAP and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'high', 'low', 'close', 'volume' columns)

    Returns:
        DataFrame with VWAP columns added
    """
    if df.empty or not all(col in df.columns for col in ['high', 'low', 'close', 'volume']):
        return df

    # Calculate typical price
    df['typical_price'] = (df['high'] + df['low'] + df['close']) / 3

    # Calculate cumulative typical price * volume
    df['tp_volume'] = df['typical_price'] * df['volume']

    # Calculate rolling VWAP (last 20 periods)
    rolling_window = 20
    df['vwap'] = df['tp_volume'].rolling(window=rolling_window).sum() / df['volume'].rolling(window=rolling_window).sum()

    # Calculate VWAP bands (standard deviation bands)
    df['vwap_std'] = df['typical_price'].rolling(window=rolling_window).std()
    df['vwap_upper'] = df['vwap'] + (2 * df['vwap_std'])
    df['vwap_lower'] = df['vwap'] - (2 * df['vwap_std'])

    # Calculate distance from VWAP
    df['vwap_distance'] = (df['close'] - df['vwap']) / df['vwap'] * 100

    # Clean up temporary columns
    df.drop(['typical_price', 'tp_volume', 'vwap_std'], axis=1, inplace=True)

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'vwap': 'DOUBLE PRECISION',
        'vwap_upper': 'DOUBLE PRECISION',
        'vwap_lower': 'DOUBLE PRECISION',
        'vwap_distance': 'DOUBLE PRECISION'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'high': [105 + i + np.random.randn() * 2 for i in range(50)],
        'low': [95 + i + np.random.randn() * 2 for i in range(50)],
        'close': [100 + i + np.random.randn() * 2 for i in range(50)],
        'volume': [1000000 + np.random.randint(-100000, 100000) for _ in range(50)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
