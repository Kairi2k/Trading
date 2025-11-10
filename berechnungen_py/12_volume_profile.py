"""
Technical Indicator Module: Volume Profile and POC (Point of Control)
Calculates volume distribution and identifies high-volume price levels
"""

import pandas as pd
import numpy as np


def calculate(df: pd.DataFrame, num_bins: int = 20) -> pd.DataFrame:
    """
    Calculate Volume Profile and POC and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'high', 'low', 'close', 'volume' columns)
        num_bins: Number of price bins for volume profile (default 20)

    Returns:
        DataFrame with volume profile columns added
    """
    if df.empty or not all(col in df.columns for col in ['high', 'low', 'close', 'volume']):
        return df

    # Calculate price range
    price_min = df['low'].min()
    price_max = df['high'].max()

    # Create price bins
    bins = np.linspace(price_min, price_max, num_bins + 1)

    # Calculate volume per bin
    volume_profile = np.zeros(num_bins)

    for idx, row in df.iterrows():
        # Find which bin this bar's price falls into
        bin_idx = np.digitize(row['close'], bins) - 1
        if 0 <= bin_idx < num_bins:
            volume_profile[bin_idx] += row['volume']

    # Find Point of Control (price level with highest volume)
    poc_bin_idx = np.argmax(volume_profile)
    poc_price = (bins[poc_bin_idx] + bins[poc_bin_idx + 1]) / 2

    # Value Area (70% of total volume)
    total_volume = volume_profile.sum()
    target_volume = total_volume * 0.70

    # Find Value Area High and Low
    sorted_indices = np.argsort(volume_profile)[::-1]  # Sort by volume descending
    cumulative_volume = 0
    value_area_bins = []

    for idx in sorted_indices:
        cumulative_volume += volume_profile[idx]
        value_area_bins.append(idx)
        if cumulative_volume >= target_volume:
            break

    value_area_high = bins[max(value_area_bins) + 1]
    value_area_low = bins[min(value_area_bins)]

    # Add columns to DataFrame
    df['poc_price'] = poc_price
    df['value_area_high'] = value_area_high
    df['value_area_low'] = value_area_low

    # Calculate distance from current price to POC
    df['poc_distance'] = (df['close'] - poc_price) / df['close'] * 100

    # Identify if price is within value area
    df['in_value_area'] = (df['close'] >= value_area_low) & (df['close'] <= value_area_high)

    # Volume at price (simplified)
    df['volume_at_price'] = df.apply(
        lambda row: volume_profile[min(np.digitize(row['close'], bins) - 1, num_bins - 1)],
        axis=1
    )

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    return {
        'poc_price': 'DOUBLE PRECISION',
        'value_area_high': 'DOUBLE PRECISION',
        'value_area_low': 'DOUBLE PRECISION',
        'poc_distance': 'DOUBLE PRECISION',
        'in_value_area': 'BOOLEAN',
        'volume_at_price': 'DOUBLE PRECISION'
    }


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'high': [105 + i + np.random.randn() * 5 for i in range(100)],
        'low': [95 + i + np.random.randn() * 5 for i in range(100)],
        'close': [100 + i + np.random.randn() * 5 for i in range(100)],
        'volume': [1000000 + np.random.randint(-200000, 200000) for _ in range(100)]
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
