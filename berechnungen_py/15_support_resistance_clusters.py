"""
Technical Indicator Module: Support/Resistance Clusters using DBSCAN
Identifies price levels with multiple touches (support/resistance zones)
"""

import pandas as pd
import numpy as np
from sklearn.cluster import DBSCAN


def calculate(df: pd.DataFrame, eps: float = 0.02, min_samples: int = 3, lookback: int = 100) -> pd.DataFrame:
    """
    Calculate support/resistance clusters using DBSCAN and add columns to DataFrame

    Args:
        df: DataFrame with OHLCV data (must have 'high', 'low' columns)
        eps: Maximum distance between two samples (as percentage, default 2%)
        min_samples: Minimum number of samples to form a cluster (default 3)
        lookback: Number of bars to analyze (default 100)

    Returns:
        DataFrame with support/resistance level columns added
    """
    if df.empty or not all(col in df.columns for col in ['high', 'low']):
        return df

    if len(df) < lookback:
        lookback = len(df)

    recent_data = df.tail(lookback)

    # Collect all swing points (highs and lows)
    price_points = []
    price_types = []

    # Add all highs and lows
    for idx, row in recent_data.iterrows():
        price_points.append(row['high'])
        price_types.append('resistance')
        price_points.append(row['low'])
        price_types.append('support')

    price_points = np.array(price_points).reshape(-1, 1)

    # Calculate eps in absolute price terms
    avg_price = np.mean(price_points)
    eps_absolute = avg_price * eps

    # Apply DBSCAN clustering
    clustering = DBSCAN(eps=eps_absolute, min_samples=min_samples).fit(price_points)

    labels = clustering.labels_

    # Extract clusters
    clusters = {}
    for i, label in enumerate(labels):
        if label != -1:  # Ignore noise points
            if label not in clusters:
                clusters[label] = []
            clusters[label].append((price_points[i][0], price_types[i]))

    # Calculate cluster centers (support/resistance levels)
    support_levels = []
    resistance_levels = []

    for label, points in clusters.items():
        prices = [p[0] for p in points]
        types = [p[1] for p in points]

        avg_price = np.mean(prices)
        touch_count = len(prices)

        # Classify as support or resistance based on majority
        support_count = sum(1 for t in types if t == 'support')
        resistance_count = sum(1 for t in types if t == 'resistance')

        if support_count >= resistance_count:
            support_levels.append({
                'price': avg_price,
                'touches': touch_count,
                'strength': touch_count * (1 - np.std(prices) / avg_price)
            })
        else:
            resistance_levels.append({
                'price': avg_price,
                'touches': touch_count,
                'strength': touch_count * (1 - np.std(prices) / avg_price)
            })

    # Sort by strength
    support_levels = sorted(support_levels, key=lambda x: x['strength'], reverse=True)
    resistance_levels = sorted(resistance_levels, key=lambda x: x['strength'], reverse=True)

    # Add top 3 support and resistance levels to DataFrame
    current_price = df['close'].iloc[-1]

    # Nearest support levels (below current price)
    nearby_supports = [s for s in support_levels if s['price'] < current_price]
    for i in range(min(3, len(nearby_supports))):
        df[f'support_level_{i+1}'] = nearby_supports[i]['price']
        df[f'support_strength_{i+1}'] = nearby_supports[i]['strength']
        df[f'support_touches_{i+1}'] = nearby_supports[i]['touches']

    # Fill missing support levels with NaN
    for i in range(len(nearby_supports), 3):
        df[f'support_level_{i+1}'] = np.nan
        df[f'support_strength_{i+1}'] = 0.0
        df[f'support_touches_{i+1}'] = 0

    # Nearest resistance levels (above current price)
    nearby_resistances = [r for r in resistance_levels if r['price'] > current_price]
    for i in range(min(3, len(nearby_resistances))):
        df[f'resistance_level_{i+1}'] = nearby_resistances[i]['price']
        df[f'resistance_strength_{i+1}'] = nearby_resistances[i]['strength']
        df[f'resistance_touches_{i+1}'] = nearby_resistances[i]['touches']

    # Fill missing resistance levels with NaN
    for i in range(len(nearby_resistances), 3):
        df[f'resistance_level_{i+1}'] = np.nan
        df[f'resistance_strength_{i+1}'] = 0.0
        df[f'resistance_touches_{i+1}'] = 0

    # Calculate distance to nearest support/resistance
    if nearby_supports:
        df['nearest_support_distance'] = (current_price - nearby_supports[0]['price']) / current_price * 100
    else:
        df['nearest_support_distance'] = np.nan

    if nearby_resistances:
        df['nearest_resistance_distance'] = (nearby_resistances[0]['price'] - current_price) / current_price * 100
    else:
        df['nearest_resistance_distance'] = np.nan

    return df


def get_column_definitions() -> dict:
    """
    Return column definitions for database schema

    Returns:
        Dict of {column_name: data_type}
    """
    columns = {}

    # Support levels (top 3)
    for i in range(1, 4):
        columns[f'support_level_{i}'] = 'DOUBLE PRECISION'
        columns[f'support_strength_{i}'] = 'DOUBLE PRECISION'
        columns[f'support_touches_{i}'] = 'INTEGER'

    # Resistance levels (top 3)
    for i in range(1, 4):
        columns[f'resistance_level_{i}'] = 'DOUBLE PRECISION'
        columns[f'resistance_strength_{i}'] = 'DOUBLE PRECISION'
        columns[f'resistance_touches_{i}'] = 'INTEGER'

    # Distance calculations
    columns['nearest_support_distance'] = 'DOUBLE PRECISION'
    columns['nearest_resistance_distance'] = 'DOUBLE PRECISION'

    return columns


if __name__ == "__main__":
    # Test the indicator
    test_data = {
        'high': [105, 108, 110, 109, 111, 110, 112, 115, 114, 113] * 10,
        'low': [95, 98, 100, 99, 101, 100, 102, 105, 104, 103] * 10,
        'close': [100, 103, 105, 104, 106, 105, 107, 110, 109, 108] * 10
    }
    df = pd.DataFrame(test_data)
    result = calculate(df)
    print(result.tail())
