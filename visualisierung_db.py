"""
Data Visualization Tool
Creates matplotlib charts with technical indicators from database
"""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
from datetime import datetime
import db_utils
import argparse


def plot_candlestick_with_indicators(ticker: str, timeframe: str, bars: int = 100,
                                     use_local: bool = False, save_path: str = None):
    """
    Create candlestick chart with technical indicators

    Args:
        ticker: Stock ticker symbol
        timeframe: Timeframe
        bars: Number of bars to display
        use_local: Use local database
        save_path: Path to save image (if None, displays chart)
    """
    print(f"Creating chart for {ticker} {timeframe}...")

    # Fetch OHLCV data
    df = db_utils.get_ohlcv_data(ticker, timeframe, use_local=use_local)

    if df.empty:
        print(f"No OHLCV data found for {ticker} {timeframe}")
        return

    # Get last N bars
    df = df.tail(bars)

    # Fetch indicators
    timestamps_str = "', '".join([str(ts) for ts in df.index])
    indicators_query = f"""
        SELECT *
        FROM indicators
        WHERE ticker = '{ticker}' AND timeframe = '{timeframe}'
        AND timestamp IN ('{timestamps_str}')
        ORDER BY timestamp
    """

    try:
        indicators_df = db_utils.postgres_to_df(indicators_query, use_local=use_local)

        if not indicators_df.empty:
            indicators_df['timestamp'] = pd.to_datetime(indicators_df['timestamp'])
            indicators_df.set_index('timestamp', inplace=True)
    except Exception as e:
        print(f"Warning: Could not load indicators: {e}")
        indicators_df = pd.DataFrame()

    # Create figure with subplots
    fig = plt.figure(figsize=(16, 12))
    gs = fig.add_gridspec(4, 1, height_ratios=[3, 1, 1, 1], hspace=0.3)

    # Subplot 1: Price + EMAs + Bollinger Bands
    ax1 = fig.add_subplot(gs[0])

    # Candlestick plot (simplified)
    for idx, row in df.iterrows():
        color = 'green' if row['close'] >= row['open'] else 'red'

        # Body
        height = abs(row['close'] - row['open'])
        bottom = min(row['open'], row['close'])
        ax1.bar(idx, height, bottom=bottom, width=0.6, color=color, alpha=0.8)

        # Wick
        ax1.plot([idx, idx], [row['low'], row['high']], color='black', linewidth=0.5)

    # EMAs
    if not indicators_df.empty:
        if 'ema_20' in indicators_df.columns:
            ax1.plot(indicators_df.index, indicators_df['ema_20'], label='EMA 20', color='blue', linewidth=1)
        if 'ema_50' in indicators_df.columns:
            ax1.plot(indicators_df.index, indicators_df['ema_50'], label='EMA 50', color='orange', linewidth=1)
        if 'ema_200' in indicators_df.columns:
            ax1.plot(indicators_df.index, indicators_df['ema_200'], label='EMA 200', color='red', linewidth=1)

        # Bollinger Bands
        if 'bb_upper' in indicators_df.columns and 'bb_lower' in indicators_df.columns:
            ax1.plot(indicators_df.index, indicators_df['bb_upper'], label='BB Upper', color='gray', linestyle='--', linewidth=1)
            ax1.plot(indicators_df.index, indicators_df['bb_lower'], label='BB Lower', color='gray', linestyle='--', linewidth=1)
            ax1.fill_between(indicators_df.index, indicators_df['bb_upper'], indicators_df['bb_lower'], alpha=0.1, color='gray')

    ax1.set_title(f"{ticker} - {timeframe}", fontsize=14, fontweight='bold')
    ax1.set_ylabel('Price', fontsize=12)
    ax1.legend(loc='upper left')
    ax1.grid(True, alpha=0.3)

    # Subplot 2: Volume
    ax2 = fig.add_subplot(gs[1], sharex=ax1)
    colors = ['green' if df['close'].iloc[i] >= df['open'].iloc[i] else 'red' for i in range(len(df))]
    ax2.bar(df.index, df['volume'], color=colors, alpha=0.5)
    ax2.set_ylabel('Volume', fontsize=12)
    ax2.grid(True, alpha=0.3)

    # Subplot 3: RSI
    ax3 = fig.add_subplot(gs[2], sharex=ax1)
    if not indicators_df.empty and 'rsi' in indicators_df.columns:
        ax3.plot(indicators_df.index, indicators_df['rsi'], label='RSI', color='purple', linewidth=1.5)
        ax3.axhline(y=70, color='red', linestyle='--', linewidth=0.8, alpha=0.5)
        ax3.axhline(y=30, color='green', linestyle='--', linewidth=0.8, alpha=0.5)
        ax3.fill_between(indicators_df.index, 30, 70, alpha=0.1, color='gray')
    ax3.set_ylabel('RSI', fontsize=12)
    ax3.set_ylim([0, 100])
    ax3.legend(loc='upper left')
    ax3.grid(True, alpha=0.3)

    # Subplot 4: MACD
    ax4 = fig.add_subplot(gs[3], sharex=ax1)
    if not indicators_df.empty:
        if 'macd_line' in indicators_df.columns:
            ax4.plot(indicators_df.index, indicators_df['macd_line'], label='MACD Line', color='blue', linewidth=1.5)
        if 'macd_signal' in indicators_df.columns:
            ax4.plot(indicators_df.index, indicators_df['macd_signal'], label='Signal Line', color='red', linewidth=1.5)
        if 'macd_histogram' in indicators_df.columns:
            colors = ['green' if x > 0 else 'red' for x in indicators_df['macd_histogram']]
            ax4.bar(indicators_df.index, indicators_df['macd_histogram'], color=colors, alpha=0.5, label='Histogram')

        ax4.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
    ax4.set_ylabel('MACD', fontsize=12)
    ax4.set_xlabel('Date', fontsize=12)
    ax4.legend(loc='upper left')
    ax4.grid(True, alpha=0.3)

    # Format x-axis
    ax4.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    plt.setp(ax4.xaxis.get_majorticklabels(), rotation=45, ha='right')

    plt.tight_layout()

    # Save or display
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Chart saved to {save_path}")
    else:
        plt.show()

    plt.close()


def create_overview_charts(config_file: str = 'config_top10.csv',
                          output_dir: str = 'charts',
                          use_local: bool = False):
    """
    Create charts for all ticker/timeframe combinations

    Args:
        config_file: CSV file with configurations
        output_dir: Directory to save charts
        use_local: Use local database
    """
    import os

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)

    # Load config
    config_df = pd.read_csv(config_file)

    print(f"Creating charts for {len(config_df)} combinations...")

    for idx, row in config_df.iterrows():
        ticker = row['ticker']
        timeframe = row['timeframe']

        output_file = os.path.join(output_dir, f"{ticker}_{timeframe}.png")

        try:
            plot_candlestick_with_indicators(
                ticker,
                timeframe,
                bars=100,
                use_local=use_local,
                save_path=output_file
            )
        except Exception as e:
            print(f"Error creating chart for {ticker} {timeframe}: {e}")

    print(f"Charts saved to {output_dir}/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description='Data Visualization Tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Display chart for AAPL 1d (interactive)
  python visualisierung_db.py --ticker AAPL --timeframe 1d

  # Save chart to file
  python visualisierung_db.py --ticker AAPL --timeframe 1d --output charts/aapl_1d.png

  # Show last 200 bars
  python visualisierung_db.py --ticker AAPL --timeframe 1d --bars 200

  # Use local database
  python visualisierung_db.py --ticker AAPL --timeframe 1d --local

  # Create charts for all tickers in config
  python visualisierung_db.py --all --config config_top10.csv --output-dir charts/
        """
    )

    parser.add_argument('--ticker', type=str,
                       help='Stock ticker symbol')
    parser.add_argument('--timeframe', type=str,
                       help='Timeframe (1mo, 1wk, 1d, 4h, 1h)')
    parser.add_argument('--bars', type=int, default=100,
                       help='Number of bars to display (default: 100)')
    parser.add_argument('--output', type=str,
                       help='Output file path (if not specified, displays chart)')
    parser.add_argument('--local', action='store_true',
                       help='Use local database')
    parser.add_argument('--all', action='store_true',
                       help='Create charts for all tickers in config')
    parser.add_argument('--config', default='config_top10.csv',
                       help='Config file (for --all mode)')
    parser.add_argument('--output-dir', default='charts',
                       help='Output directory (for --all mode)')

    args = parser.parse_args()

    # Initialize database
    db_utils.init_connection_pool(use_local=args.local)

    # Bulk chart creation
    if args.all:
        create_overview_charts(
            config_file=args.config,
            output_dir=args.output_dir,
            use_local=args.local
        )
    # Single chart
    elif args.ticker and args.timeframe:
        plot_candlestick_with_indicators(
            ticker=args.ticker,
            timeframe=args.timeframe,
            bars=args.bars,
            use_local=args.local,
            save_path=args.output
        )
    else:
        parser.print_help()

    db_utils.close_connection_pool(use_local=args.local)
