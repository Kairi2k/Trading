"""
Technical Indicator Module: Weighted Trendlines
Calculates trendlines using polynomial fitting with emphasis on recent data
"""

import pandas as pd
import numpy as np


def calculate(df: pd.DataFrame, degree: int = 2, lookback: int = 50) -> pd.DataFrame:
    """
    Calculate weighted trendlines using polynomial fitting and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'close' column)
        degree: Polynomial degree (1=linear, 2=quadratic, default 2)
        lookback: Number of bars for trendline calculation (default 50)

    Returns:
        DataFrame with weighted trendline columns added
    """
    if df.empty or 'close' not in df.columns:
        return df

    if len(df) < lookback:
        lookback = len(df)

    recent_data = df.tail(lookback).copy()

    # Prepare data
    X = np.arange(len(recent_data))
    y = recent_data['close'].values

    # Create weights (recent data has more weight)
    weights = np.linspace(0.5, 1.0, len(recent_data))

    # Fit weighted polynomial
    coefficients = np.polyfit(X, y, degree, w=weights)
    poly_func = np.poly1d(coefficients)

    # Calculate trendline for all bars
    all_X = np.arange(len(df))
    df['trendline_weighted'] = poly_func(all_X)

    # Calculate upper and lower bounds (standard deviation bands)
    residuals = y - poly_func(X)
    std_dev = np.std(residuals)

    df['trendline_upper'] = df['trendline_weighted'] + (2 * std_dev)
    df['trendline_lower'] = df['trendline_weighted'] - (2 * std_dev)

    # Calculate distance from trendline
    df['trendline_distance'] = (df['close'] - df['trendline_weighted']) / df['trendline_weighted'] * 100

    # Store polynomial coefficients (line storage system)
    for i, coef in enumerate(coefficients):
        df[f'trendline_coef_{i}'] = coef

    # Calculate trendline slope (first derivative)
    if degree >= 1:
        df['trendline_slope'] = coefficients[0] if degree == 1 else 2 * coefficients[0] * all_X + coefficients[1]

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'trendline_weighted': 'DOUBLE PRECISION',
        'trendline_upper': 'DOUBLE PRECISION',
        'trendline_lower': 'DOUBLE PRECISION',
        'trendline_distance': 'DOUBLE PRECISION',
        'trendline_coef_0': 'DOUBLE PRECISION',
        'trendline_coef_1': 'DOUBLE PRECISION',
        'trendline_coef_2': 'DOUBLE PRECISION',
        'trendline_slope': 'DOUBLE PRECISION'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'close': [100 + i * 0.5 + np.random.randn() * 2 for i in range(100)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
