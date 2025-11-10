"""
Technical Indicator Module: Andrew's Pitchfork (3 Varianten)
Calculates Standard, Schiff, and Modified Schiff pitchforks
"""

import pandas as pd
import numpy as np


def calculate_standard_pitchfork(p1, p2, p3):
    """
    Calculate Standard Andrew's Pitchfork

    Args:
        p1, p2, p3: Tuples of (index, price) for three pivot points

    Returns:
        Dict with pitchfork line parameters (slope/intercept)
    """
    # Median line starts from P1 and goes through midpoint of P2-P3
    midpoint_x = (p2[0] + p3[0]) / 2
    midpoint_y = (p2[1] + p3[1]) / 2

    # Calculate slope of median line
    if midpoint_x != p1[0]:
        median_slope = (midpoint_y - p1[1]) / (midpoint_x - p1[0])
    else:
        median_slope = 0

    median_intercept = p1[1] - median_slope * p1[0]

    # Upper line parallel to median, passing through P2 or P3 (whichever is higher)
    upper_point = p2 if p2[1] > p3[1] else p3
    upper_intercept = upper_point[1] - median_slope * upper_point[0]

    # Lower line parallel to median, passing through P2 or P3 (whichever is lower)
    lower_point = p3 if p3[1] < p2[1] else p2
    lower_intercept = lower_point[1] - median_slope * lower_point[0]

    return {
        'median_slope': median_slope,
        'median_intercept': median_intercept,
        'upper_slope': median_slope,
        'upper_intercept': upper_intercept,
        'lower_slope': median_slope,
        'lower_intercept': lower_intercept
    }


def calculate_schiff_pitchfork(p1, p2, p3):
    """
    Calculate Schiff Pitchfork (starts from midpoint of P1-P2)

    Args:
        p1, p2, p3: Tuples of (index, price) for three pivot points

    Returns:
        Dict with pitchfork line parameters
    """
    # Start point is midpoint of P1-P2
    start_x = (p1[0] + p2[0]) / 2
    start_y = (p1[1] + p2[1]) / 2

    # Median line goes through midpoint of P2-P3
    midpoint_x = (p2[0] + p3[0]) / 2
    midpoint_y = (p2[1] + p3[1]) / 2

    if midpoint_x != start_x:
        median_slope = (midpoint_y - start_y) / (midpoint_x - start_x)
    else:
        median_slope = 0

    median_intercept = start_y - median_slope * start_x

    # Parallel lines through P2 and P3
    upper_point = p2 if p2[1] > p3[1] else p3
    upper_intercept = upper_point[1] - median_slope * upper_point[0]

    lower_point = p3 if p3[1] < p2[1] else p2
    lower_intercept = lower_point[1] - median_slope * lower_point[0]

    return {
        'schiff_median_slope': median_slope,
        'schiff_median_intercept': median_intercept,
        'schiff_upper_slope': median_slope,
        'schiff_upper_intercept': upper_intercept,
        'schiff_lower_slope': median_slope,
        'schiff_lower_intercept': lower_intercept
    }


def calculate_modified_schiff_pitchfork(p1, p2, p3):
    """
    Calculate Modified Schiff Pitchfork (starts from midpoint of P1-midpoint(P2-P3))

    Args:
        p1, p2, p3: Tuples of (index, price) for three pivot points

    Returns:
        Dict with pitchfork line parameters
    """
    # Midpoint of P2-P3
    mid_p2_p3_x = (p2[0] + p3[0]) / 2
    mid_p2_p3_y = (p2[1] + p3[1]) / 2

    # Start point is midpoint of P1 and midpoint(P2-P3)
    start_x = (p1[0] + mid_p2_p3_x) / 2
    start_y = (p1[1] + mid_p2_p3_y) / 2

    # Median line slope
    if mid_p2_p3_x != start_x:
        median_slope = (mid_p2_p3_y - start_y) / (mid_p2_p3_x - start_x)
    else:
        median_slope = 0

    median_intercept = start_y - median_slope * start_x

    # Parallel lines through P2 and P3
    upper_point = p2 if p2[1] > p3[1] else p3
    upper_intercept = upper_point[1] - median_slope * upper_point[0]

    lower_point = p3 if p3[1] < p2[1] else p2
    lower_intercept = lower_point[1] - median_slope * lower_point[0]

    return {
        'mod_schiff_median_slope': median_slope,
        'mod_schiff_median_intercept': median_intercept,
        'mod_schiff_upper_slope': median_slope,
        'mod_schiff_upper_intercept': upper_intercept,
        'mod_schiff_lower_slope': median_slope,
        'mod_schiff_lower_intercept': lower_intercept
    }


def calculate(df: pd.DataFrame, lookback: int = 100) -> pd.DataFrame:
    """
    Calculate Andrew's Pitchfork (3 variants) and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'high', 'low' columns)
        lookback: Number of bars to look back for pivot points

    Returns:
        DataFrame with pitchfork line parameters added
    """
    if df.empty or not all(col in df.columns for col in ['high', 'low']):
        return df

    if len(df) < lookback:
        lookback = len(df)

    recent_data = df.tail(lookback)

    # Find three significant pivots
    # P1: Lowest low
    p1_idx = recent_data['low'].idxmin()
    p1_price = recent_data.loc[p1_idx, 'low']
    p1 = (recent_data.index.get_loc(p1_idx), p1_price)

    # P2: Highest high after P1
    after_p1 = recent_data.loc[p1_idx:]
    if len(after_p1) > 1:
        p2_idx = after_p1['high'].idxmax()
        p2_price = after_p1.loc[p2_idx, 'high']
        p2 = (recent_data.index.get_loc(p2_idx), p2_price)
    else:
        p2 = (p1[0] + 10, p1_price + 10)  # Default fallback

    # P3: Lowest low after P2
    after_p2 = recent_data.loc[p2_idx:] if len(after_p1) > 1 else after_p1
    if len(after_p2) > 1:
        p3_idx = after_p2['low'].idxmin()
        p3_price = after_p2.loc[p3_idx, 'low']
        p3 = (recent_data.index.get_loc(p3_idx), p3_price)
    else:
        p3 = (p2[0] + 10, p2[1] - 5)  # Default fallback

    # Calculate all three variants
    standard = calculate_standard_pitchfork(p1, p2, p3)
    schiff = calculate_schiff_pitchfork(p1, p2, p3)
    modified_schiff = calculate_modified_schiff_pitchfork(p1, p2, p3)

    # Store line parameters (line storage system - slopes/intercepts)
    for key, value in standard.items():
        df[f'pitchfork_{key}'] = value

    for key, value in schiff.items():
        df[f'pitchfork_{key}'] = value

    for key, value in modified_schiff.items():
        df[f'pitchfork_{key}'] = value

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        # Standard Pitchfork
        'pitchfork_median_slope': 'DOUBLE PRECISION',
        'pitchfork_median_intercept': 'DOUBLE PRECISION',
        'pitchfork_upper_slope': 'DOUBLE PRECISION',
        'pitchfork_upper_intercept': 'DOUBLE PRECISION',
        'pitchfork_lower_slope': 'DOUBLE PRECISION',
        'pitchfork_lower_intercept': 'DOUBLE PRECISION',
        # Schiff Pitchfork
        'pitchfork_schiff_median_slope': 'DOUBLE PRECISION',
        'pitchfork_schiff_median_intercept': 'DOUBLE PRECISION',
        'pitchfork_schiff_upper_slope': 'DOUBLE PRECISION',
        'pitchfork_schiff_upper_intercept': 'DOUBLE PRECISION',
        'pitchfork_schiff_lower_slope': 'DOUBLE PRECISION',
        'pitchfork_schiff_lower_intercept': 'DOUBLE PRECISION',
        # Modified Schiff Pitchfork
        'pitchfork_mod_schiff_median_slope': 'DOUBLE PRECISION',
        'pitchfork_mod_schiff_median_intercept': 'DOUBLE PRECISION',
        'pitchfork_mod_schiff_upper_slope': 'DOUBLE PRECISION',
        'pitchfork_mod_schiff_upper_intercept': 'DOUBLE PRECISION',
        'pitchfork_mod_schiff_lower_slope': 'DOUBLE PRECISION',
        'pitchfork_mod_schiff_lower_intercept': 'DOUBLE PRECISION'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'high': [105 + i + np.random.randn() * 5 for i in range(150)],
        'low': [95 + i + np.random.randn() * 5 for i in range(150)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
