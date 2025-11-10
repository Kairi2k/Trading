"""
Technical Indicator Module: Ichimoku Cloud
Calculates Tenkan-sen, Kijun-sen, Senkou Span A/B, and Chikou Span
"""

import pandas as pd
import numpy as np


def calculate(df: pd.DataFrame,
              tenkan_period: int = 9,
              kijun_period: int = 26,
              senkou_span_b_period: int = 52,
              displacement: int = 26) -> pd.DataFrame:
    """
    Calculate Ichimoku Cloud indicators and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'high', 'low', 'close' columns)
        tenkan_period: Tenkan-sen (Conversion Line) period (default 9)
        kijun_period: Kijun-sen (Base Line) period (default 26)
        senkou_span_b_period: Senkou Span B period (default 52)
        displacement: Displacement for Senkou Spans (default 26)

    Returns:
        DataFrame with Ichimoku indicators added
    """
    if df.empty or not all(col in df.columns for col in ['high', 'low', 'close']):
        return df

    # Tenkan-sen (Conversion Line): (9-period high + 9-period low) / 2
    df['ichimoku_tenkan'] = (
        df['high'].rolling(window=tenkan_period).max() +
        df['low'].rolling(window=tenkan_period).min()
    ) / 2

    # Kijun-sen (Base Line): (26-period high + 26-period low) / 2
    df['ichimoku_kijun'] = (
        df['high'].rolling(window=kijun_period).max() +
        df['low'].rolling(window=kijun_period).min()
    ) / 2

    # Senkou Span A (Leading Span A): (Tenkan-sen + Kijun-sen) / 2, displaced forward
    df['ichimoku_senkou_a'] = ((df['ichimoku_tenkan'] + df['ichimoku_kijun']) / 2).shift(displacement)

    # Senkou Span B (Leading Span B): (52-period high + 52-period low) / 2, displaced forward
    df['ichimoku_senkou_b'] = (
        (df['high'].rolling(window=senkou_span_b_period).max() +
         df['low'].rolling(window=senkou_span_b_period).min()) / 2
    ).shift(displacement)

    # Chikou Span (Lagging Span): Close displaced backwards
    df['ichimoku_chikou'] = df['close'].shift(-displacement)

    # Cloud thickness (spread between Senkou Span A and B)
    df['ichimoku_cloud_thickness'] = abs(df['ichimoku_senkou_a'] - df['ichimoku_senkou_b'])

    # Cloud color (bullish if Senkou A > Senkou B)
    df['ichimoku_cloud_bullish'] = df['ichimoku_senkou_a'] > df['ichimoku_senkou_b']

    # Price position relative to cloud
    df['ichimoku_above_cloud'] = df['close'] > df[['ichimoku_senkou_a', 'ichimoku_senkou_b']].max(axis=1)
    df['ichimoku_below_cloud'] = df['close'] < df[['ichimoku_senkou_a', 'ichimoku_senkou_b']].min(axis=1)
    df['ichimoku_in_cloud'] = ~df['ichimoku_above_cloud'] & ~df['ichimoku_below_cloud']

    # TK Cross (Tenkan-Kijun cross)
    df['ichimoku_tk_bullish'] = (df['ichimoku_tenkan'] > df['ichimoku_kijun']) & \
                                 (df['ichimoku_tenkan'].shift(1) <= df['ichimoku_kijun'].shift(1))
    df['ichimoku_tk_bearish'] = (df['ichimoku_tenkan'] < df['ichimoku_kijun']) & \
                                 (df['ichimoku_tenkan'].shift(1) >= df['ichimoku_kijun'].shift(1))

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'ichimoku_tenkan': 'DOUBLE PRECISION',
        'ichimoku_kijun': 'DOUBLE PRECISION',
        'ichimoku_senkou_a': 'DOUBLE PRECISION',
        'ichimoku_senkou_b': 'DOUBLE PRECISION',
        'ichimoku_chikou': 'DOUBLE PRECISION',
        'ichimoku_cloud_thickness': 'DOUBLE PRECISION',
        'ichimoku_cloud_bullish': 'BOOLEAN',
        'ichimoku_above_cloud': 'BOOLEAN',
        'ichimoku_below_cloud': 'BOOLEAN',
        'ichimoku_in_cloud': 'BOOLEAN',
        'ichimoku_tk_bullish': 'BOOLEAN',
        'ichimoku_tk_bearish': 'BOOLEAN'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'high': [105 + i + np.random.randn() * 2 for i in range(100)],
        'low': [95 + i + np.random.randn() * 2 for i in range(100)],
        'close': [100 + i + np.random.randn() * 2 for i in range(100)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
