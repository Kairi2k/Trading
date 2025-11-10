"""
Technical Indicator Module: RSI with Bollinger Bands
Calculates RSI and applies Bollinger Bands to RSI
"""

import pandas as pd
import numpy as np


def calculate_rsi(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """
    Calculate Relative Strength Index (RSI)

    Args:
        df: DataFrame with 'close' column
        period: RSI period (default 14)

    Returns:
        Series with RSI values
    """
    delta = df['close'].diff()

    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))

    return rsi


def calculate(df: pd.DataFrame, rsi_period: int = 14, bb_period: int = 20) -> pd.DataFrame:
    """
    Calculate RSI with Bollinger Bands and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'close' column)
        rsi_period: RSI calculation period (default 14)
        bb_period: Bollinger Bands period for RSI (default 20)

    Returns:
        DataFrame with RSI and RSI Bollinger Band columns added
    """
    if df.empty or 'close' not in df.columns:
        return df

    # Calculate RSI
    df['rsi'] = calculate_rsi(df, period=rsi_period)

    # Apply Bollinger Bands to RSI
    df['rsi_bb_middle'] = df['rsi'].rolling(window=bb_period).mean()

    rolling_std = df['rsi'].rolling(window=bb_period).std()

    df['rsi_bb_upper'] = df['rsi_bb_middle'] + (rolling_std * 2)
    df['rsi_bb_lower'] = df['rsi_bb_middle'] - (rolling_std * 2)

    # Identify overbought/oversold conditions
    df['rsi_overbought'] = df['rsi'] > 70
    df['rsi_oversold'] = df['rsi'] < 30

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'rsi': 'DOUBLE PRECISION',
        'rsi_bb_upper': 'DOUBLE PRECISION',
        'rsi_bb_middle': 'DOUBLE PRECISION',
        'rsi_bb_lower': 'DOUBLE PRECISION',
        'rsi_overbought': 'BOOLEAN',
        'rsi_oversold': 'BOOLEAN'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'close': [100 + i + np.random.randn() * 5 for i in range(100)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
