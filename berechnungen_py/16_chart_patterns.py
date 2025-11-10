"""
Technical Indicator Module: Chart Pattern Engine
Identifies flags, triangles, wedges, and other chart patterns
"""

import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression


def detect_flag_pattern(df: pd.DataFrame, lookback: int = 20) -> dict:
    """
    Detect flag patterns (consolidation after strong move)

    Args:
        df: DataFrame with OHLCV data
        lookback: Lookback period

    Returns:
        Dict with flag pattern info
    """
    if len(df) < lookback:
        return {'flag_detected': False}

    recent = df.tail(lookback)

    # Check for strong move before consolidation
    initial_move = (recent['close'].iloc[-1] - recent['close'].iloc[0]) / recent['close'].iloc[0]

    # Check for consolidation (low volatility)
    volatility = recent['close'].std() / recent['close'].mean()

    if abs(initial_move) > 0.05 and volatility < 0.03:
        return {
            'flag_detected': True,
            'flag_direction': 'bullish' if initial_move > 0 else 'bearish',
            'flag_strength': abs(initial_move) / volatility
        }

    return {'flag_detected': False}


def detect_triangle_pattern(df: pd.DataFrame, lookback: int = 30) -> dict:
    """
    Detect triangle patterns (converging highs and lows)

    Args:
        df: DataFrame with OHLCV data
        lookback: Lookback period

    Returns:
        Dict with triangle pattern info
    """
    if len(df) < lookback:
        return {'triangle_detected': False}

    recent = df.tail(lookback)

    # Fit trendlines to highs and lows
    X = np.arange(len(recent)).reshape(-1, 1)

    highs = recent['high'].values
    lows = recent['low'].values

    high_model = LinearRegression().fit(X, highs)
    low_model = LinearRegression().fit(X, lows)

    high_slope = high_model.coef_[0]
    low_slope = low_model.coef_[0]

    # Ascending triangle: flat top, rising bottom
    if abs(high_slope) < 0.1 and low_slope > 0.1:
        return {
            'triangle_detected': True,
            'triangle_type': 'ascending',
            'triangle_convergence': abs(high_slope - low_slope)
        }

    # Descending triangle: flat bottom, falling top
    if abs(low_slope) < 0.1 and high_slope < -0.1:
        return {
            'triangle_detected': True,
            'triangle_type': 'descending',
            'triangle_convergence': abs(high_slope - low_slope)
        }

    # Symmetrical triangle: converging slopes
    if high_slope < -0.1 and low_slope > 0.1:
        return {
            'triangle_detected': True,
            'triangle_type': 'symmetrical',
            'triangle_convergence': abs(high_slope - low_slope)
        }

    return {'triangle_detected': False}


def detect_wedge_pattern(df: pd.DataFrame, lookback: int = 30) -> dict:
    """
    Detect wedge patterns (converging trendlines in same direction)

    Args:
        df: DataFrame with OHLCV data
        lookback: Lookback period

    Returns:
        Dict with wedge pattern info
    """
    if len(df) < lookback:
        return {'wedge_detected': False}

    recent = df.tail(lookback)

    X = np.arange(len(recent)).reshape(-1, 1)

    highs = recent['high'].values
    lows = recent['low'].values

    high_model = LinearRegression().fit(X, highs)
    low_model = LinearRegression().fit(X, lows)

    high_slope = high_model.coef_[0]
    low_slope = low_model.coef_[0]

    # Rising wedge: both slopes positive, converging
    if high_slope > 0 and low_slope > 0 and high_slope < low_slope:
        return {
            'wedge_detected': True,
            'wedge_type': 'rising',
            'wedge_convergence': abs(high_slope - low_slope)
        }

    # Falling wedge: both slopes negative, converging
    if high_slope < 0 and low_slope < 0 and high_slope > low_slope:
        return {
            'wedge_detected': True,
            'wedge_type': 'falling',
            'wedge_convergence': abs(high_slope - low_slope)
        }

    return {'wedge_detected': False}


def calculate(df: pd.DataFrame) -> pd.DataFrame:
    """
    Detect chart patterns and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data

    Returns:
        DataFrame with chart pattern columns added
    """
    if df.empty or not all(col in df.columns for col in ['high', 'low', 'close']):
        return df

    # Detect flag patterns
    flag_info = detect_flag_pattern(df, lookback=20)
    df['pattern_flag'] = flag_info.get('flag_detected', False)
    df['pattern_flag_direction'] = flag_info.get('flag_direction', 'none')
    df['pattern_flag_strength'] = flag_info.get('flag_strength', 0.0)

    # Detect triangle patterns
    triangle_info = detect_triangle_pattern(df, lookback=30)
    df['pattern_triangle'] = triangle_info.get('triangle_detected', False)
    df['pattern_triangle_type'] = triangle_info.get('triangle_type', 'none')
    df['pattern_triangle_convergence'] = triangle_info.get('triangle_convergence', 0.0)

    # Detect wedge patterns
    wedge_info = detect_wedge_pattern(df, lookback=30)
    df['pattern_wedge'] = wedge_info.get('wedge_detected', False)
    df['pattern_wedge_type'] = wedge_info.get('wedge_type', 'none')
    df['pattern_wedge_convergence'] = wedge_info.get('wedge_convergence', 0.0)

    # Pattern summary
    df['pattern_count'] = (
        df['pattern_flag'].astype(int) +
        df['pattern_triangle'].astype(int) +
        df['pattern_wedge'].astype(int)
    )

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'pattern_flag': 'BOOLEAN',
        'pattern_flag_direction': 'TEXT',
        'pattern_flag_strength': 'DOUBLE PRECISION',
        'pattern_triangle': 'BOOLEAN',
        'pattern_triangle_type': 'TEXT',
        'pattern_triangle_convergence': 'DOUBLE PRECISION',
        'pattern_wedge': 'BOOLEAN',
        'pattern_wedge_type': 'TEXT',
        'pattern_wedge_convergence': 'DOUBLE PRECISION',
        'pattern_count': 'INTEGER'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'high': [105 + i * 0.2 + np.random.randn() for i in range(100)],
        'low': [95 + i * 0.3 + np.random.randn() for i in range(100)],
        'close': [100 + i * 0.25 + np.random.randn() for i in range(100)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
