"""
Flask Backend API for Trading Analysis Dashboard
Provides REST API endpoints for data visualization and pipeline control
"""

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
import pandas as pd
import json
import os
from datetime import datetime, timedelta
import db_utils
import subprocess
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for frontend access

# Initialize database connection
db_utils.init_connection_pool()


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})


@app.route('/api/stats', methods=['GET'])
def get_pipeline_stats():
    """
    Get pipeline statistics

    Returns:
        JSON with row counts, ticker counts, etc.
    """
    try:
        stats = {}

        # OHLCV stats
        ohlcv_query = """
            SELECT
                COUNT(*) as total_rows,
                COUNT(DISTINCT ticker) as ticker_count,
                COUNT(DISTINCT timeframe) as timeframe_count,
                MIN(timestamp) as earliest_data,
                MAX(timestamp) as latest_data
            FROM ohlcv
        """
        ohlcv_result = db_utils.execute_query(ohlcv_query)[0]
        stats['ohlcv'] = {
            'total_rows': ohlcv_result[0],
            'ticker_count': ohlcv_result[1],
            'timeframe_count': ohlcv_result[2],
            'earliest_data': str(ohlcv_result[3]) if ohlcv_result[3] else None,
            'latest_data': str(ohlcv_result[4]) if ohlcv_result[4] else None
        }

        # Pivots stats
        pivots_query = """
            SELECT
                COUNT(*) as total_pivots,
                SUM(CASE WHEN is_major THEN 1 ELSE 0 END) as major_pivots,
                COUNT(DISTINCT ticker) as ticker_count
            FROM pivots
        """
        pivots_result = db_utils.execute_query(pivots_query)[0]
        stats['pivots'] = {
            'total_pivots': pivots_result[0],
            'major_pivots': pivots_result[1],
            'ticker_count': pivots_result[2]
        }

        # Indicators stats
        indicators_query = """
            SELECT
                COUNT(*) as total_rows,
                COUNT(DISTINCT ticker) as ticker_count,
                MAX(timestamp) as latest_update
            FROM indicators
        """
        indicators_result = db_utils.execute_query(indicators_query)[0]
        stats['indicators'] = {
            'total_rows': indicators_result[0],
            'ticker_count': indicators_result[1],
            'latest_update': str(indicators_result[2]) if indicators_result[2] else None
        }

        # Confluence stats
        confluence_query = """
            SELECT
                COUNT(*) as total_rows,
                COUNT(CASE WHEN setup_quality = 'excellent' THEN 1 END) as excellent_setups,
                COUNT(CASE WHEN setup_quality = 'good' THEN 1 END) as good_setups,
                COUNT(CASE WHEN setup_direction = 'bullish' THEN 1 END) as bullish_setups,
                COUNT(CASE WHEN setup_direction = 'bearish' THEN 1 END) as bearish_setups
            FROM indicators
            WHERE overall_confluence_score IS NOT NULL
        """
        confluence_result = db_utils.execute_query(confluence_query)[0]
        stats['confluence'] = {
            'total_analyzed': confluence_result[0],
            'excellent_setups': confluence_result[1],
            'good_setups': confluence_result[2],
            'bullish_setups': confluence_result[3],
            'bearish_setups': confluence_result[4]
        }

        return jsonify(stats)

    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/tickers', methods=['GET'])
def get_tickers():
    """
    Get list of all available tickers

    Returns:
        JSON with ticker list
    """
    try:
        query = "SELECT DISTINCT ticker FROM ohlcv ORDER BY ticker"
        results = db_utils.execute_query(query)
        tickers = [row[0] for row in results]

        return jsonify({'tickers': tickers, 'count': len(tickers)})

    except Exception as e:
        logger.error(f"Error getting tickers: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/ticker/<ticker>/timeframes', methods=['GET'])
def get_ticker_timeframes(ticker):
    """
    Get available timeframes for a specific ticker

    Args:
        ticker: Stock ticker symbol

    Returns:
        JSON with timeframe list
    """
    try:
        query = "SELECT DISTINCT timeframe FROM ohlcv WHERE ticker = %s ORDER BY timeframe"
        results = db_utils.execute_query(query, (ticker,))
        timeframes = [row[0] for row in results]

        return jsonify({'ticker': ticker, 'timeframes': timeframes, 'count': len(timeframes)})

    except Exception as e:
        logger.error(f"Error getting timeframes: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/ticker/<ticker>/<timeframe>/ohlcv', methods=['GET'])
def get_ohlcv(ticker, timeframe):
    """
    Get OHLCV data for a ticker/timeframe

    Query params:
        - limit: Number of bars (default 100)

    Returns:
        JSON with OHLCV data
    """
    try:
        limit = request.args.get('limit', 100, type=int)

        query = f"""
            SELECT timestamp, open, high, low, close, volume
            FROM ohlcv
            WHERE ticker = %s AND timeframe = %s
            ORDER BY timestamp DESC
            LIMIT %s
        """

        df = db_utils.postgres_to_df(
            query.replace('%s', f"'{ticker}'").replace('%s', f"'{timeframe}'", 1).replace('%s', str(limit), 2)
        )

        df['timestamp'] = df['timestamp'].astype(str)
        data = df.to_dict(orient='records')

        return jsonify({
            'ticker': ticker,
            'timeframe': timeframe,
            'bars': len(data),
            'data': data
        })

    except Exception as e:
        logger.error(f"Error getting OHLCV: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/ticker/<ticker>/<timeframe>/indicators', methods=['GET'])
def get_indicators(ticker, timeframe):
    """
    Get indicator data for a ticker/timeframe

    Returns:
        JSON with latest indicator values
    """
    try:
        query = f"""
            SELECT *
            FROM indicators
            WHERE ticker = '{ticker}' AND timeframe = '{timeframe}'
            ORDER BY timestamp DESC
            LIMIT 1
        """

        df = db_utils.postgres_to_df(query)

        if df.empty:
            return jsonify({'error': 'No indicator data found'}), 404

        # Convert to dict
        data = df.to_dict(orient='records')[0]

        # Convert timestamp to string
        if 'timestamp' in data:
            data['timestamp'] = str(data['timestamp'])

        return jsonify({
            'ticker': ticker,
            'timeframe': timeframe,
            'indicators': data
        })

    except Exception as e:
        logger.error(f"Error getting indicators: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/top_setups', methods=['GET'])
def get_top_setups():
    """
    Get top trading setups based on confluence score

    Query params:
        - quality: Filter by setup quality (excellent, good, moderate)
        - direction: Filter by direction (bullish, bearish)
        - limit: Number of results (default 20)

    Returns:
        JSON with top setups
    """
    try:
        quality = request.args.get('quality', None)
        direction = request.args.get('direction', None)
        limit = request.args.get('limit', 20, type=int)

        where_clauses = ["overall_confluence_score IS NOT NULL"]

        if quality:
            where_clauses.append(f"setup_quality = '{quality}'")

        if direction:
            where_clauses.append(f"setup_direction = '{direction}'")

        where_str = " AND ".join(where_clauses)

        query = f"""
            SELECT
                ticker,
                timeframe,
                timestamp,
                overall_confluence_score,
                setup_quality,
                setup_direction,
                trend_confluence_score,
                momentum_confluence_score,
                sr_confluence_count,
                pattern_confluence_count
            FROM indicators
            WHERE {where_str}
            ORDER BY overall_confluence_score DESC, timestamp DESC
            LIMIT {limit}
        """

        df = db_utils.postgres_to_df(query)

        df['timestamp'] = df['timestamp'].astype(str)
        data = df.to_dict(orient='records')

        return jsonify({
            'count': len(data),
            'setups': data
        })

    except Exception as e:
        logger.error(f"Error getting top setups: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/export/<format>', methods=['GET'])
def export_data(format):
    """
    Export data in CSV or JSON format

    Args:
        format: 'csv' or 'json'

    Query params:
        - ticker: Stock ticker (optional)
        - timeframe: Timeframe (optional)

    Returns:
        File download
    """
    try:
        ticker = request.args.get('ticker', None)
        timeframe = request.args.get('timeframe', None)

        where_clauses = []
        if ticker:
            where_clauses.append(f"ticker = '{ticker}'")
        if timeframe:
            where_clauses.append(f"timeframe = '{timeframe}'")

        where_str = " AND ".join(where_clauses) if where_clauses else "1=1"

        query = f"""
            SELECT * FROM indicators
            WHERE {where_str}
            ORDER BY ticker, timeframe, timestamp
        """

        df = db_utils.postgres_to_df(query)

        if df.empty:
            return jsonify({'error': 'No data found'}), 404

        # Export to file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"export_{timestamp}.{format}"
        filepath = f"data/{filename}"

        os.makedirs('data', exist_ok=True)

        if format == 'csv':
            df.to_csv(filepath, index=False)
        elif format == 'json':
            df.to_json(filepath, orient='records', indent=2)
        else:
            return jsonify({'error': 'Invalid format. Use csv or json'}), 400

        return send_file(filepath, as_attachment=True)

    except Exception as e:
        logger.error(f"Error exporting data: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/pipeline/status', methods=['GET'])
def get_pipeline_status():
    """
    Get pipeline execution status

    Returns:
        JSON with status from pipeline_status.txt
    """
    try:
        status_file = 'logs/pipeline_status.txt'

        if not os.path.exists(status_file):
            return jsonify({'message': 'No pipeline runs yet'})

        # Read last 20 lines
        with open(status_file, 'r') as f:
            lines = f.readlines()[-20:]

        status_entries = []
        for line in lines:
            parts = line.strip().split(' | ')
            if len(parts) >= 3:
                status_entries.append({
                    'timestamp': parts[0],
                    'phase': parts[1],
                    'status': parts[2],
                    'message': parts[3] if len(parts) > 3 else ''
                })

        return jsonify({
            'recent_runs': status_entries
        })

    except Exception as e:
        logger.error(f"Error getting pipeline status: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/pipeline/run', methods=['POST'])
def run_pipeline():
    """
    Start pipeline execution

    JSON body:
        - config: Config file (default: config_top10.csv)
        - full: Full recalculation (default: false)
        - workers: Number of workers (default: auto)

    Returns:
        JSON with execution status
    """
    try:
        data = request.get_json()
        config = data.get('config', 'config_top10.csv')
        full = data.get('full', False)
        workers = data.get('workers', None)

        # Build command
        cmd = ['python', 'run_full_pipeline.py', '--config', config]

        if full:
            cmd.append('--full')

        if workers:
            cmd.extend(['--workers', str(workers)])

        # Run in background
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )

        return jsonify({
            'message': 'Pipeline started',
            'pid': process.pid,
            'config': config,
            'full_recalc': full,
            'workers': workers
        })

    except Exception as e:
        logger.error(f"Error starting pipeline: {e}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
