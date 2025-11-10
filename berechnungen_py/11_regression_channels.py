"""
Technical Indicator Module: Regression Channels
Calculates linear regression line and parallel channels
"""

import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression


def calculate(df: pd.DataFrame, lookback: int = 50) -> pd.DataFrame:
    """
    Calculate regression channels and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'close' column)
        lookback: Number of bars for regression calculation (default 50)

    Returns:
        DataFrame with regression channel columns added
    """
    if df.empty or 'close' not in df.columns:
        return df

    if len(df) < lookback:
        lookback = len(df)

    # Use last N bars for regression
    recent_data = df.tail(lookback).copy()

    # Prepare data for regression
    X = np.arange(len(recent_data)).reshape(-1, 1)
    y = recent_data['close'].values

    # Fit linear regression
    model = LinearRegression()
    model.fit(X, y)

    # Calculate regression line
    regression_line = model.predict(X)

    # Calculate residuals (distance from regression line)
    residuals = y - regression_line

    # Calculate channel width (2 standard deviations)
    std_dev = np.std(residuals)

    # Store slope and intercept as line parameters (line storage system)
    df['regression_slope'] = model.coef_[0]
    df['regression_intercept'] = model.intercept_

    # Calculate regression line for all bars (extrapolate)
    all_X = np.arange(len(df)).reshape(-1, 1)
    df['regression_line'] = model.predict(all_X)

    # Calculate upper and lower channels
    df['regression_upper'] = df['regression_line'] + (2 * std_dev)
    df['regression_lower'] = df['regression_line'] - (2 * std_dev)

    # Calculate distance from regression line
    df['regression_distance'] = (df['close'] - df['regression_line']) / df['regression_line'] * 100

    # R-squared (trend strength)
    df['regression_r_squared'] = model.score(X, y)

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'regression_slope': 'DOUBLE PRECISION',
        'regression_intercept': 'DOUBLE PRECISION',
        'regression_line': 'DOUBLE PRECISION',
        'regression_upper': 'DOUBLE PRECISION',
        'regression_lower': 'DOUBLE PRECISION',
        'regression_distance': 'DOUBLE PRECISION',
        'regression_r_squared': 'DOUBLE PRECISION'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'close': [100 + i * 0.5 + np.random.randn() * 2 for i in range(100)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
