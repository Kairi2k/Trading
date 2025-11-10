"""
Technical Indicator Module: Volume Indicators
Calculates OBV, Volume SMA, Volume Ratio, and other volume-based indicators
"""

import pandas as pd
import numpy as np


def calculate(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate volume indicators and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'close', 'volume' columns)

    Returns:
        DataFrame with volume indicator columns added
    """
    if df.empty or not all(col in df.columns for col in ['close', 'volume']):
        return df

    # On-Balance Volume (OBV)
    df['obv'] = 0
    for i in range(1, len(df)):
        if df['close'].iloc[i] > df['close'].iloc[i-1]:
            df.loc[df.index[i], 'obv'] = df['obv'].iloc[i-1] + df['volume'].iloc[i]
        elif df['close'].iloc[i] < df['close'].iloc[i-1]:
            df.loc[df.index[i], 'obv'] = df['obv'].iloc[i-1] - df['volume'].iloc[i]
        else:
            df.loc[df.index[i], 'obv'] = df['obv'].iloc[i-1]

    # Volume SMA (20-period)
    df['volume_sma'] = df['volume'].rolling(window=20).mean()

    # Volume Ratio (current volume / average volume)
    df['volume_ratio'] = df['volume'] / df['volume_sma']

    # High volume bars (volume > 1.5x average)
    df['high_volume'] = df['volume_ratio'] > 1.5

    # Low volume bars (volume < 0.5x average)
    df['low_volume'] = df['volume_ratio'] < 0.5

    # Accumulation/Distribution Line (A/D Line)
    df['mfm'] = ((df['close'] - df['low']) - (df['high'] - df['close'])) / (df['high'] - df['low'])
    df['mfm'] = df['mfm'].fillna(0)  # Handle division by zero
    df['mf_volume'] = df['mfm'] * df['volume']
    df['ad_line'] = df['mf_volume'].cumsum()

    # Volume Weighted Moving Average (VWMA)
    df['vwma'] = (df['close'] * df['volume']).rolling(window=20).sum() / df['volume'].rolling(window=20).sum()

    # Volume Momentum (Rate of change of volume)
    df['volume_momentum'] = df['volume'].pct_change(periods=10)

    # Volume Trend (OBV EMA)
    df['obv_ema'] = df['obv'].ewm(span=20, adjust=False).mean()
    df['obv_trend'] = df['obv'] > df['obv_ema']

    # Clean up temporary columns
    df.drop(['mfm', 'mf_volume'], axis=1, inplace=True)

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'obv': 'DOUBLE PRECISION',
        'volume_sma': 'DOUBLE PRECISION',
        'volume_ratio': 'DOUBLE PRECISION',
        'high_volume': 'BOOLEAN',
        'low_volume': 'BOOLEAN',
        'ad_line': 'DOUBLE PRECISION',
        'vwma': 'DOUBLE PRECISION',
        'volume_momentum': 'DOUBLE PRECISION',
        'obv_ema': 'DOUBLE PRECISION',
        'obv_trend': 'BOOLEAN'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'close': [100 + i + np.random.randn() * 2 for i in range(50)],
        'high': [105 + i + np.random.randn() * 2 for i in range(50)],
        'low': [95 + i + np.random.randn() * 2 for i in range(50)],
        'volume': [1000000 + np.random.randint(-200000, 200000) for _ in range(50)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
