"""
Database Utility Functions for Trading Analysis System
Provides PostgreSQL connection pooling, table management, and data operations
"""

import os
import psycopg2
from psycopg2 import pool, extras
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import pandas as pd
from typing import Optional, Dict, List, Tuple
import logging
from contextlib import contextmanager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Database Configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', '192.168.178.74'),
    'port': int(os.getenv('DB_PORT', '5432')),
    'database': os.getenv('DB_NAME', 'trading_v2'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'trading_2024')
}

# Local Shadow DB Configuration
LOCAL_DB_CONFIG = {
    'host': os.getenv('LOCAL_DB_HOST', 'localhost'),
    'port': int(os.getenv('LOCAL_DB_PORT', '5432')),
    'database': os.getenv('LOCAL_DB_NAME', 'trading_local'),
    'user': os.getenv('LOCAL_DB_USER', 'postgres'),
    'password': os.getenv('LOCAL_DB_PASSWORD', 'postgres')
}

# Global connection pool
_connection_pool = None
_local_connection_pool = None


def init_connection_pool(min_conn=1, max_conn=20, use_local=False):
    """
    Initialize PostgreSQL connection pool with UTF-8 encoding

    Args:
        min_conn: Minimum connections in pool
        max_conn: Maximum connections in pool
        use_local: If True, use local DB config instead of remote
    """
    global _connection_pool, _local_connection_pool

    config = LOCAL_DB_CONFIG if use_local else DB_CONFIG
    pool_var = '_local_connection_pool' if use_local else '_connection_pool'

    try:
        if use_local and _local_connection_pool is None:
            _local_connection_pool = psycopg2.pool.ThreadedConnectionPool(
                min_conn, max_conn,
                **config,
                client_encoding='UTF8'
            )
            logger.info(f"Local connection pool initialized: {config['host']}:{config['port']}/{config['database']}")
        elif not use_local and _connection_pool is None:
            _connection_pool = psycopg2.pool.ThreadedConnectionPool(
                min_conn, max_conn,
                **config,
                client_encoding='UTF8'
            )
            logger.info(f"Connection pool initialized: {config['host']}:{config['port']}/{config['database']}")
    except Exception as e:
        logger.error(f"Failed to initialize connection pool: {e}")
        raise


def close_connection_pool(use_local=False):
    """Close all connections in the pool"""
    global _connection_pool, _local_connection_pool

    pool = _local_connection_pool if use_local else _connection_pool

    if pool:
        pool.closeall()
        if use_local:
            _local_connection_pool = None
        else:
            _connection_pool = None
        logger.info("Connection pool closed")


@contextmanager
def get_db_connection(use_local=False):
    """
    Context manager for database connections from pool

    Usage:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT ...")
    """
    pool = _local_connection_pool if use_local else _connection_pool

    if pool is None:
        init_connection_pool(use_local=use_local)
        pool = _local_connection_pool if use_local else _connection_pool

    conn = pool.getconn()
    try:
        yield conn
    finally:
        pool.putconn(conn)


def execute_query(query: str, params: Optional[tuple] = None, use_local=False) -> List[tuple]:
    """
    Execute a SELECT query and return results

    Args:
        query: SQL query string
        params: Query parameters
        use_local: Use local DB if True

    Returns:
        List of result tuples
    """
    with get_db_connection(use_local=use_local) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        results = cursor.fetchall()
        cursor.close()
        return results


def execute_modify(query: str, params: Optional[tuple] = None, use_local=False) -> int:
    """
    Execute INSERT/UPDATE/DELETE query

    Args:
        query: SQL query string
        params: Query parameters
        use_local: Use local DB if True

    Returns:
        Number of affected rows
    """
    with get_db_connection(use_local=use_local) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        affected = cursor.rowcount
        conn.commit()
        cursor.close()
        return affected


def create_tables(use_local=False):
    """
    Create main tables: ohlcv, pivots, indicators
    Auto-migration handles schema updates
    """
    with get_db_connection(use_local=use_local) as conn:
        cursor = conn.cursor()

        # OHLCV Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ohlcv (
                id SERIAL PRIMARY KEY,
                ticker VARCHAR(20) NOT NULL,
                timeframe VARCHAR(10) NOT NULL,
                timestamp TIMESTAMP NOT NULL,
                open DOUBLE PRECISION,
                high DOUBLE PRECISION,
                low DOUBLE PRECISION,
                close DOUBLE PRECISION,
                volume BIGINT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(ticker, timeframe, timestamp)
            )
        """)

        # Pivots Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pivots (
                id SERIAL PRIMARY KEY,
                ticker VARCHAR(20) NOT NULL,
                timeframe VARCHAR(10) NOT NULL,
                timestamp TIMESTAMP NOT NULL,
                pivot_type VARCHAR(10),
                price DOUBLE PRECISION,
                is_major BOOLEAN DEFAULT FALSE,
                strength DOUBLE PRECISION,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(ticker, timeframe, timestamp, pivot_type)
            )
        """)

        # Indicators Table (will be extended by auto-migration)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS indicators (
                id SERIAL PRIMARY KEY,
                ticker VARCHAR(20) NOT NULL,
                timeframe VARCHAR(10) NOT NULL,
                timestamp TIMESTAMP NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(ticker, timeframe, timestamp)
            )
        """)

        # Create indexes for performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_ohlcv_ticker_timeframe
            ON ohlcv(ticker, timeframe, timestamp DESC)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_pivots_ticker_timeframe
            ON pivots(ticker, timeframe, timestamp DESC)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_indicators_ticker_timeframe
            ON indicators(ticker, timeframe, timestamp DESC)
        """)

        conn.commit()
        cursor.close()
        logger.info("Tables created/verified successfully")


def get_existing_columns(table_name: str, use_local=False) -> List[str]:
    """Get list of existing columns in a table"""
    query = """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = %s
    """
    results = execute_query(query, (table_name,), use_local=use_local)
    return [row[0] for row in results]


def add_columns_if_missing(table_name: str, columns: Dict[str, str], use_local=False):
    """
    Auto-migration: Add columns to table if they don't exist

    Args:
        table_name: Name of the table
        columns: Dict of {column_name: data_type}
        use_local: Use local DB if True
    """
    existing_columns = get_existing_columns(table_name, use_local=use_local)

    with get_db_connection(use_local=use_local) as conn:
        cursor = conn.cursor()

        for col_name, col_type in columns.items():
            if col_name not in existing_columns:
                try:
                    query = f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}"
                    cursor.execute(query)
                    logger.info(f"Added column {col_name} ({col_type}) to {table_name}")
                except Exception as e:
                    logger.error(f"Failed to add column {col_name}: {e}")

        conn.commit()
        cursor.close()


def df_to_postgres(df: pd.DataFrame, table_name: str, use_local=False,
                   conflict_columns: Optional[List[str]] = None):
    """
    Bulk insert/upsert DataFrame to PostgreSQL table

    Args:
        df: DataFrame to insert
        table_name: Target table name
        use_local: Use local DB if True
        conflict_columns: Columns for ON CONFLICT clause
    """
    if df.empty:
        logger.warning(f"Empty DataFrame, skipping insert to {table_name}")
        return

    # Remove duplicates within DataFrame
    if conflict_columns:
        df = df.drop_duplicates(subset=conflict_columns, keep='last')

    with get_db_connection(use_local=use_local) as conn:
        cursor = conn.cursor()

        # Prepare column names and values
        columns = df.columns.tolist()
        values = [tuple(row) for row in df.values]

        # Build INSERT query
        cols_str = ', '.join(columns)
        placeholders = ', '.join(['%s'] * len(columns))

        if conflict_columns:
            conflict_str = ', '.join(conflict_columns)
            update_cols = [c for c in columns if c not in conflict_columns]
            update_str = ', '.join([f"{c} = EXCLUDED.{c}" for c in update_cols])

            query = f"""
                INSERT INTO {table_name} ({cols_str})
                VALUES ({placeholders})
                ON CONFLICT ({conflict_str})
                DO UPDATE SET {update_str}
            """
        else:
            query = f"""
                INSERT INTO {table_name} ({cols_str})
                VALUES ({placeholders})
            """

        # Execute batch insert
        try:
            extras.execute_batch(cursor, query, values, page_size=1000)
            conn.commit()
            logger.info(f"Inserted/updated {len(values)} rows to {table_name}")
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to insert data to {table_name}: {e}")
            raise
        finally:
            cursor.close()


def postgres_to_df(query: str, use_local=False) -> pd.DataFrame:
    """
    Execute query and return results as DataFrame

    Args:
        query: SQL query string
        use_local: Use local DB if True

    Returns:
        DataFrame with query results
    """
    with get_db_connection(use_local=use_local) as conn:
        df = pd.read_sql_query(query, conn)
    return df


def get_ohlcv_data(ticker: str, timeframe: str, use_local=False) -> pd.DataFrame:
    """
    Retrieve OHLCV data for a ticker/timeframe

    Args:
        ticker: Stock ticker symbol
        timeframe: Timeframe (1mo, 1wk, 1d, 4h, 1h)
        use_local: Use local DB if True

    Returns:
        DataFrame with OHLCV data sorted by timestamp
    """
    query = """
        SELECT timestamp, open, high, low, close, volume
        FROM ohlcv
        WHERE ticker = %s AND timeframe = %s
        ORDER BY timestamp ASC
    """

    with get_db_connection(use_local=use_local) as conn:
        df = pd.read_sql_query(query, conn, params=(ticker, timeframe))

    if not df.empty:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)

    return df


def get_last_timestamp(ticker: str, timeframe: str, use_local=False) -> Optional[pd.Timestamp]:
    """Get the last available timestamp for a ticker/timeframe"""
    query = """
        SELECT MAX(timestamp) as last_ts
        FROM ohlcv
        WHERE ticker = %s AND timeframe = %s
    """

    result = execute_query(query, (ticker, timeframe), use_local=use_local)

    if result and result[0][0]:
        return pd.to_datetime(result[0][0])
    return None


def test_connection(use_local=False) -> bool:
    """Test database connection"""
    try:
        with get_db_connection(use_local=use_local) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
        logger.info("Database connection successful")
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False


if __name__ == "__main__":
    # Test database connection and create tables
    print("Testing database connection...")
    if test_connection():
        print("Connection successful!")
        print("\nCreating tables...")
        create_tables()
        print("Tables created successfully!")
    else:
        print("Connection failed. Please check your database configuration.")
