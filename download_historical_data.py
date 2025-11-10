"""
Historical Data Downloader
Downloads OHLCV data from Yahoo Finance and saves to database
"""

import pandas as pd
import yfinance as yf
import logging
from datetime import datetime
import db_utils
from tqdm import tqdm
import argparse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/data_download.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def download_ticker_data(ticker: str, timeframe: str, period: str = 'max', use_local: bool = False):
    """
    Download historical data for a ticker/timeframe

    Args:
        ticker: Stock ticker symbol
        timeframe: Timeframe (1mo, 1wk, 1d, 4h, 1h)
        period: Period to download (1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
        use_local: Save to local database

    Returns:
        Number of bars downloaded
    """
    logger.info(f"Downloading {ticker} {timeframe}...")

    try:
        # Map timeframes to yfinance intervals
        interval_map = {
            '1mo': '1mo',
            '1wk': '1wk',
            '1d': '1d',
            '4h': '1h',  # yfinance doesn't have 4h, use 1h and resample
            '1h': '1h'
        }

        interval = interval_map.get(timeframe, '1d')

        # Download data
        ticker_obj = yf.Ticker(ticker)
        df = ticker_obj.history(period=period, interval=interval)

        if df.empty:
            logger.warning(f"No data available for {ticker} {timeframe}")
            return 0

        # Resample if needed (for 4h)
        if timeframe == '4h' and interval == '1h':
            df = df.resample('4H').agg({
                'Open': 'first',
                'High': 'max',
                'Low': 'min',
                'Close': 'last',
                'Volume': 'sum'
            }).dropna()

        # Prepare DataFrame for database
        df_reset = df.reset_index()

        # Rename columns to match database schema
        df_reset.columns = df_reset.columns.str.lower()

        if 'date' in df_reset.columns:
            df_reset = df_reset.rename(columns={'date': 'timestamp'})
        elif 'datetime' in df_reset.columns:
            df_reset = df_reset.rename(columns={'datetime': 'timestamp'})

        # Add ticker and timeframe
        df_reset['ticker'] = ticker
        df_reset['timeframe'] = timeframe

        # Select relevant columns
        columns_to_keep = ['ticker', 'timeframe', 'timestamp', 'open', 'high', 'low', 'close', 'volume']
        df_final = df_reset[columns_to_keep]

        # Save to database
        db_utils.df_to_postgres(
            df_final,
            'ohlcv',
            use_local=use_local,
            conflict_columns=['ticker', 'timeframe', 'timestamp']
        )

        logger.info(f"Downloaded {len(df_final)} bars for {ticker} {timeframe}")

        return len(df_final)

    except Exception as e:
        logger.error(f"Error downloading {ticker} {timeframe}: {e}")
        return 0


def download_all_from_config(config_file: str = 'config_top10.csv',
                             period: str = 'max',
                             use_local: bool = False):
    """
    Download all ticker/timeframe combinations from config file

    Args:
        config_file: CSV file with ticker/timeframe combinations
        period: Period to download (default: max)
        use_local: Save to local database
    """
    logger.info("=" * 80)
    logger.info("Historical Data Download")
    logger.info("=" * 80)

    # Initialize database
    db_utils.init_connection_pool(use_local=use_local)
    db_utils.create_tables(use_local=use_local)

    # Load configuration
    config_df = pd.read_csv(config_file)
    total_combinations = len(config_df)

    logger.info(f"Downloading {total_combinations} ticker/timeframe combinations")
    logger.info(f"Period: {period}")
    logger.info(f"Target: {'Local' if use_local else 'Remote'} database")

    total_bars = 0
    successful = 0
    failed = 0

    # Use tqdm for progress bar
    for idx, row in tqdm(config_df.iterrows(), total=total_combinations, desc="Downloading"):
        ticker = row['ticker']
        timeframe = row['timeframe']

        try:
            bars = download_ticker_data(ticker, timeframe, period=period, use_local=use_local)
            total_bars += bars

            if bars > 0:
                successful += 1
            else:
                failed += 1

        except Exception as e:
            logger.error(f"Failed to download {ticker} {timeframe}: {e}")
            failed += 1

    # Summary
    logger.info("=" * 80)
    logger.info("Download Complete")
    logger.info(f"Total bars downloaded: {total_bars:,}")
    logger.info(f"Successful: {successful}/{total_combinations}")
    logger.info(f"Failed: {failed}/{total_combinations}")
    logger.info("=" * 80)

    db_utils.close_connection_pool(use_local=use_local)


def update_recent_data(config_file: str = 'config_top10.csv',
                      period: str = '5d',
                      use_local: bool = False):
    """
    Update only recent data (incremental download)

    Args:
        config_file: CSV file with ticker/timeframe combinations
        period: Recent period to download (default: 5d)
        use_local: Save to local database
    """
    logger.info("Updating recent data (incremental)...")
    download_all_from_config(config_file=config_file, period=period, use_local=use_local)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description='Historical Data Downloader',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download all data from config (Top 10)
  python download_historical_data.py --config config_top10.csv

  # Download full S&P 500
  python download_historical_data.py --config config.csv

  # Download last 2 years only
  python download_historical_data.py --config config_top10.csv --period 2y

  # Update recent data (last 5 days)
  python download_historical_data.py --config config_top10.csv --period 5d

  # Download to local database
  python download_historical_data.py --config config_top10.csv --local

  # Download single ticker
  python download_historical_data.py --ticker AAPL --timeframe 1d --period 1y
        """
    )

    parser.add_argument('--config', default='config_top10.csv',
                       help='Config file path (default: config_top10.csv)')
    parser.add_argument('--period', default='max',
                       help='Period to download (1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)')
    parser.add_argument('--local', action='store_true',
                       help='Use local database instead of remote')
    parser.add_argument('--ticker', type=str,
                       help='Single ticker to download (optional)')
    parser.add_argument('--timeframe', type=str,
                       help='Timeframe for single ticker (optional)')

    args = parser.parse_args()

    # Single ticker download
    if args.ticker and args.timeframe:
        db_utils.init_connection_pool(use_local=args.local)
        db_utils.create_tables(use_local=args.local)

        bars = download_ticker_data(
            args.ticker,
            args.timeframe,
            period=args.period,
            use_local=args.local
        )

        logger.info(f"Downloaded {bars} bars for {args.ticker} {args.timeframe}")

        db_utils.close_connection_pool(use_local=args.local)

    # Bulk download from config
    else:
        download_all_from_config(
            config_file=args.config,
            period=args.period,
            use_local=args.local
        )
