"""
Technical Indicator Module: Gap Detection and Tracking
Identifies and tracks price gaps (up/down gaps)
"""

import pandas as pd
import numpy as np


def calculate(df: pd.DataFrame, gap_threshold: float = 0.01) -> pd.DataFrame:
    """
    Detect and track price gaps and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'high', 'low', 'open', 'close' columns)
        gap_threshold: Minimum gap size as percentage (default 1%)

    Returns:
        DataFrame with gap columns added
    """
    if df.empty or not all(col in df.columns for col in ['high', 'low', 'open', 'close']):
        return df

    # Get previous bar's high and low
    df['prev_high'] = df['high'].shift(1)
    df['prev_low'] = df['low'].shift(1)

    # Detect gap up (current low > previous high)
    df['gap_up'] = df['low'] > df['prev_high']

    # Detect gap down (current high < previous low)
    df['gap_down'] = df['high'] < df['prev_low']

    # Calculate gap size
    df['gap_size'] = 0.0

    # Gap up size
    gap_up_mask = df['gap_up']
    df.loc[gap_up_mask, 'gap_size'] = (df.loc[gap_up_mask, 'low'] - df.loc[gap_up_mask, 'prev_high']) / df.loc[gap_up_mask, 'prev_high']

    # Gap down size
    gap_down_mask = df['gap_down']
    df.loc[gap_down_mask, 'gap_size'] = (df.loc[gap_down_mask, 'prev_low'] - df.loc[gap_down_mask, 'high']) / df.loc[gap_down_mask, 'prev_low']

    # Filter by threshold
    df['gap_up'] = df['gap_up'] & (df['gap_size'] >= gap_threshold)
    df['gap_down'] = df['gap_down'] & (df['gap_size'] >= gap_threshold)

    # Mark if gap is filled
    df['gap_filled'] = False

    # Track unfilled gaps
    for idx in range(1, len(df)):
        # Check if current bar fills a previous gap
        if df['gap_up'].iloc[idx - 1]:
            # Gap up is filled if price goes back below previous high
            gap_level = df['prev_high'].iloc[idx]
            if df['low'].iloc[idx] <= gap_level:
                df.loc[df.index[idx], 'gap_filled'] = True

        if df['gap_down'].iloc[idx - 1]:
            # Gap down is filled if price goes back above previous low
            gap_level = df['prev_low'].iloc[idx]
            if df['high'].iloc[idx] >= gap_level:
                df.loc[df.index[idx], 'gap_filled'] = True

    # Calculate nearest unfilled gap level
    df['nearest_gap_level'] = np.nan

    # Count unfilled gaps in lookback period
    df['unfilled_gaps_count'] = 0

    lookback = 50
    for idx in range(lookback, len(df)):
        recent_gaps_up = df['gap_up'].iloc[idx - lookback:idx].sum()
        recent_gaps_down = df['gap_down'].iloc[idx - lookback:idx].sum()
        df.loc[df.index[idx], 'unfilled_gaps_count'] = recent_gaps_up + recent_gaps_down

    # Clean up temporary columns
    df.drop(['prev_high', 'prev_low'], axis=1, inplace=True)

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'gap_up': 'BOOLEAN',
        'gap_down': 'BOOLEAN',
        'gap_size': 'DOUBLE PRECISION',
        'gap_filled': 'BOOLEAN',
        'nearest_gap_level': 'DOUBLE PRECISION',
        'unfilled_gaps_count': 'INTEGER'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'open': [100, 102, 108, 107, 105, 104, 103, 102, 101, 100],
        'high': [101, 103, 110, 108, 106, 105, 104, 103, 102, 101],
        'low': [99, 101, 107, 106, 104, 103, 102, 101, 100, 99],
        'close': [100.5, 102.5, 109, 107, 105, 104, 103, 102, 101, 100]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result)
