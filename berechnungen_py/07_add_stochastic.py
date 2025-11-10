"""
Technical Indicator Module: Stochastic Oscillator
Calculates %K and %D lines
"""

import pandas as pd
import numpy as np


def calculate(df: pd.DataFrame, k_period: int = 14, d_period: int = 3) -> pd.DataFrame:
    """
    Calculate Stochastic Oscillator and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'high', 'low', 'close' columns)
        k_period: %K period (default 14)
        d_period: %D smoothing period (default 3)

    Returns:
        DataFrame with Stochastic columns added
    """
    if df.empty or not all(col in df.columns for col in ['high', 'low', 'close']):
        return df

    # Calculate %K
    lowest_low = df['low'].rolling(window=k_period).min()
    highest_high = df['high'].rolling(window=k_period).max()

    df['stoch_k'] = 100 * (df['close'] - lowest_low) / (highest_high - lowest_low)

    # Calculate %D (SMA of %K)
    df['stoch_d'] = df['stoch_k'].rolling(window=d_period).mean()

    # Identify overbought/oversold conditions
    df['stoch_overbought'] = df['stoch_k'] > 80
    df['stoch_oversold'] = df['stoch_k'] < 20

    # Identify bullish/bearish crossovers
    df['stoch_bullish'] = (df['stoch_k'] > df['stoch_d']) & (df['stoch_k'].shift(1) <= df['stoch_d'].shift(1))
    df['stoch_bearish'] = (df['stoch_k'] < df['stoch_d']) & (df['stoch_k'].shift(1) >= df['stoch_d'].shift(1))

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'stoch_k': 'DOUBLE PRECISION',
        'stoch_d': 'DOUBLE PRECISION',
        'stoch_overbought': 'BOOLEAN',
        'stoch_oversold': 'BOOLEAN',
        'stoch_bullish': 'BOOLEAN',
        'stoch_bearish': 'BOOLEAN'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'high': [105 + i + np.random.randn() * 2 for i in range(50)],
        'low': [95 + i + np.random.randn() * 2 for i in range(50)],
        'close': [100 + i + np.random.randn() * 2 for i in range(50)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
