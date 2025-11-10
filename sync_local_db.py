"""
Local Database Synchronization
Syncs data between remote (QNAP NAS) and local shadow database
"""

import argparse
import logging
import time
from datetime import datetime
import db_utils

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/db_sync.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def sync_table(table_name: str, direction: str = 'remote_to_local', batch_size: int = 10000):
    """
    Sync a single table between remote and local databases

    Args:
        table_name: Name of the table to sync
        direction: 'remote_to_local' or 'local_to_remote'
        batch_size: Number of rows to process per batch
    """
    logger.info(f"Syncing table '{table_name}' ({direction})...")

    try:
        if direction == 'remote_to_local':
            source_local = False
            target_local = True
        else:
            source_local = True
            target_local = False

        # Get total row count from source
        count_query = f"SELECT COUNT(*) FROM {table_name}"
        result = db_utils.execute_query(count_query, use_local=source_local)
        total_rows = result[0][0]

        logger.info(f"Total rows in source: {total_rows:,}")

        if total_rows == 0:
            logger.warning(f"No data in source table {table_name}")
            return

        # Sync in batches
        offset = 0
        synced_rows = 0

        while offset < total_rows:
            # Fetch batch from source
            query = f"""
                SELECT * FROM {table_name}
                ORDER BY id
                LIMIT {batch_size} OFFSET {offset}
            """

            df = db_utils.postgres_to_df(query, use_local=source_local)

            if df.empty:
                break

            # Determine conflict columns based on table
            if table_name == 'ohlcv':
                conflict_cols = ['ticker', 'timeframe', 'timestamp']
            elif table_name == 'pivots':
                conflict_cols = ['ticker', 'timeframe', 'timestamp', 'pivot_type']
            elif table_name == 'indicators':
                conflict_cols = ['ticker', 'timeframe', 'timestamp']
            else:
                conflict_cols = ['id']

            # Remove 'id' column for upsert (will be auto-generated)
            if 'id' in df.columns and 'id' not in conflict_cols:
                df = df.drop('id', axis=1)

            # Insert into target
            db_utils.df_to_postgres(
                df,
                table_name,
                use_local=target_local,
                conflict_columns=conflict_cols
            )

            synced_rows += len(df)
            offset += batch_size

            # Progress update
            progress = (synced_rows / total_rows) * 100
            logger.info(f"Progress: {progress:.1f}% ({synced_rows:,}/{total_rows:,})")

        logger.info(f"Table '{table_name}' synced successfully: {synced_rows:,} rows")

    except Exception as e:
        logger.error(f"Error syncing table '{table_name}': {e}")
        raise


def sync_all_tables(direction: str = 'remote_to_local'):
    """
    Sync all main tables

    Args:
        direction: 'remote_to_local' or 'local_to_remote'
    """
    logger.info("=" * 80)
    logger.info(f"Starting database synchronization: {direction}")
    logger.info("=" * 80)

    start_time = time.time()

    # Initialize both connection pools
    db_utils.init_connection_pool(use_local=False)  # Remote
    db_utils.init_connection_pool(use_local=True)   # Local

    # Create tables in target if they don't exist
    target_local = (direction == 'remote_to_local')
    db_utils.create_tables(use_local=target_local)

    tables = ['ohlcv', 'pivots', 'indicators']

    for table in tables:
        try:
            sync_table(table, direction=direction)
        except Exception as e:
            logger.error(f"Failed to sync table {table}: {e}")
            continue

    elapsed = time.time() - start_time

    logger.info("=" * 80)
    logger.info("Synchronization complete!")
    logger.info(f"Total duration: {elapsed/60:.1f} minutes")
    logger.info("=" * 80)

    # Close connection pools
    db_utils.close_connection_pool(use_local=False)
    db_utils.close_connection_pool(use_local=True)


def sync_incremental(direction: str = 'remote_to_local', lookback_hours: int = 24):
    """
    Sync only recent data (incremental sync)

    Args:
        direction: 'remote_to_local' or 'local_to_remote'
        lookback_hours: Hours to look back for updates
    """
    logger.info(f"Starting incremental sync (last {lookback_hours} hours)...")

    start_time = time.time()

    # Initialize both connection pools
    db_utils.init_connection_pool(use_local=False)
    db_utils.init_connection_pool(use_local=True)

    if direction == 'remote_to_local':
        source_local = False
        target_local = True
    else:
        source_local = True
        target_local = False

    tables = ['ohlcv', 'pivots', 'indicators']

    for table in tables:
        try:
            # Get recent data from source
            query = f"""
                SELECT * FROM {table}
                WHERE created_at >= NOW() - INTERVAL '{lookback_hours} hours'
                ORDER BY created_at
            """

            df = db_utils.postgres_to_df(query, use_local=source_local)

            if df.empty:
                logger.info(f"No recent updates in {table}")
                continue

            # Determine conflict columns
            if table == 'ohlcv':
                conflict_cols = ['ticker', 'timeframe', 'timestamp']
            elif table == 'pivots':
                conflict_cols = ['ticker', 'timeframe', 'timestamp', 'pivot_type']
            elif table == 'indicators':
                conflict_cols = ['ticker', 'timeframe', 'timestamp']
            else:
                conflict_cols = ['id']

            # Remove 'id' column
            if 'id' in df.columns and 'id' not in conflict_cols:
                df = df.drop('id', axis=1)

            # Insert into target
            db_utils.df_to_postgres(
                df,
                table,
                use_local=target_local,
                conflict_columns=conflict_cols
            )

            logger.info(f"Synced {len(df):,} recent rows from {table}")

        except Exception as e:
            logger.error(f"Error syncing {table}: {e}")
            continue

    elapsed = time.time() - start_time

    logger.info(f"Incremental sync complete in {elapsed:.1f} seconds")

    # Close connection pools
    db_utils.close_connection_pool(use_local=False)
    db_utils.close_connection_pool(use_local=True)


def check_sync_status():
    """
    Check and compare row counts between remote and local databases
    """
    logger.info("Checking synchronization status...")

    # Initialize both connection pools
    db_utils.init_connection_pool(use_local=False)
    db_utils.init_connection_pool(use_local=True)

    tables = ['ohlcv', 'pivots', 'indicators']

    logger.info("=" * 80)
    logger.info("DATABASE SYNCHRONIZATION STATUS")
    logger.info("=" * 80)

    for table in tables:
        try:
            # Get remote count
            remote_query = f"SELECT COUNT(*) FROM {table}"
            remote_result = db_utils.execute_query(remote_query, use_local=False)
            remote_count = remote_result[0][0]

            # Get local count
            local_result = db_utils.execute_query(remote_query, use_local=True)
            local_count = local_result[0][0]

            # Calculate difference
            diff = remote_count - local_count
            diff_pct = (diff / remote_count * 100) if remote_count > 0 else 0

            logger.info(f"\nTable: {table}")
            logger.info(f"  Remote: {remote_count:,} rows")
            logger.info(f"  Local:  {local_count:,} rows")
            logger.info(f"  Difference: {diff:,} rows ({diff_pct:+.1f}%)")

            if diff == 0:
                logger.info(f"  Status: ✓ In sync")
            elif diff > 0:
                logger.info(f"  Status: ⚠ Local behind by {diff:,} rows")
            else:
                logger.info(f"  Status: ⚠ Local ahead by {abs(diff):,} rows")

        except Exception as e:
            logger.error(f"Error checking {table}: {e}")

    logger.info("=" * 80)

    # Close connection pools
    db_utils.close_connection_pool(use_local=False)
    db_utils.close_connection_pool(use_local=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description='Database Synchronization Tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Sync all data from remote to local
  python sync_local_db.py --full

  # Sync from local to remote
  python sync_local_db.py --full --direction local_to_remote

  # Incremental sync (last 24 hours)
  python sync_local_db.py --incremental

  # Incremental sync (last 48 hours)
  python sync_local_db.py --incremental --lookback 48

  # Check sync status
  python sync_local_db.py --status
        """
    )

    parser.add_argument('--full', action='store_true',
                       help='Full database sync')
    parser.add_argument('--incremental', action='store_true',
                       help='Incremental sync (recent data only)')
    parser.add_argument('--status', action='store_true',
                       help='Check synchronization status')
    parser.add_argument('--direction', default='remote_to_local',
                       choices=['remote_to_local', 'local_to_remote'],
                       help='Sync direction (default: remote_to_local)')
    parser.add_argument('--lookback', type=int, default=24,
                       help='Hours to look back for incremental sync (default: 24)')

    args = parser.parse_args()

    if args.status:
        check_sync_status()
    elif args.full:
        sync_all_tables(direction=args.direction)
    elif args.incremental:
        sync_incremental(direction=args.direction, lookback_hours=args.lookback)
    else:
        parser.print_help()
