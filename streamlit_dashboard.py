"""
Streamlit Dashboard for Trading Analysis System
Interactive web interface for data visualization and analysis
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import db_utils
import sys

# Page configuration
st.set_page_config(
    page_title="Trading Analysis Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize database connection
@st.cache_resource
def init_db():
    db_utils.init_connection_pool()
    return True

init_db()


# Sidebar
st.sidebar.title("📊 Trading Analysis")
st.sidebar.markdown("---")

# Navigation
page = st.sidebar.radio(
    "Navigation",
    ["Overview", "Ticker Analysis", "Top Setups", "Pipeline Status", "Database Stats"]
)

st.sidebar.markdown("---")

# Database selection
use_local = st.sidebar.checkbox("Use Local Database", value=False)

# Main title
st.title("Trading Analysis System Dashboard")

# ============================================================================
# PAGE: OVERVIEW
# ============================================================================
if page == "Overview":
    st.header("System Overview")

    col1, col2, col3, col4 = st.columns(4)

    try:
        # OHLCV count
        ohlcv_count = db_utils.execute_query(
            "SELECT COUNT(*) FROM ohlcv",
            use_local=use_local
        )[0][0]

        # Pivots count
        pivots_count = db_utils.execute_query(
            "SELECT COUNT(*) FROM pivots",
            use_local=use_local
        )[0][0]

        # Indicators count
        indicators_count = db_utils.execute_query(
            "SELECT COUNT(*) FROM indicators",
            use_local=use_local
        )[0][0]

        # Ticker count
        ticker_count = db_utils.execute_query(
            "SELECT COUNT(DISTINCT ticker) FROM ohlcv",
            use_local=use_local
        )[0][0]

        col1.metric("Total Bars", f"{ohlcv_count:,}")
        col2.metric("Pivots Detected", f"{pivots_count:,}")
        col3.metric("Indicator Rows", f"{indicators_count:,}")
        col4.metric("Tickers", f"{ticker_count:,}")

        st.markdown("---")

        # Recent updates
        st.subheader("Recent Data Updates")

        recent_query = """
            SELECT
                ticker,
                timeframe,
                MAX(timestamp) as latest_bar,
                COUNT(*) as bar_count
            FROM ohlcv
            GROUP BY ticker, timeframe
            ORDER BY MAX(timestamp) DESC
            LIMIT 10
        """

        recent_df = db_utils.postgres_to_df(recent_query, use_local=use_local)

        if not recent_df.empty:
            recent_df['latest_bar'] = pd.to_datetime(recent_df['latest_bar'])
            st.dataframe(recent_df, use_container_width=True)
        else:
            st.info("No data available")

    except Exception as e:
        st.error(f"Error loading overview: {e}")


# ============================================================================
# PAGE: TICKER ANALYSIS
# ============================================================================
elif page == "Ticker Analysis":
    st.header("Ticker Analysis")

    try:
        # Get ticker list
        tickers_query = "SELECT DISTINCT ticker FROM ohlcv ORDER BY ticker"
        tickers = [row[0] for row in db_utils.execute_query(tickers_query, use_local=use_local)]

        # Ticker selection
        col1, col2 = st.columns(2)

        with col1:
            selected_ticker = st.selectbox("Select Ticker", tickers)

        with col2:
            # Get timeframes for selected ticker
            timeframes_query = f"SELECT DISTINCT timeframe FROM ohlcv WHERE ticker = '{selected_ticker}' ORDER BY timeframe"
            timeframes = [row[0] for row in db_utils.execute_query(timeframes_query, use_local=use_local)]
            selected_timeframe = st.selectbox("Select Timeframe", timeframes)

        if selected_ticker and selected_timeframe:
            # Fetch OHLCV data
            ohlcv_df = db_utils.get_ohlcv_data(selected_ticker, selected_timeframe, use_local=use_local)

            if not ohlcv_df.empty:
                # Candlestick chart
                st.subheader(f"{selected_ticker} - {selected_timeframe}")

                fig = go.Figure(data=[go.Candlestick(
                    x=ohlcv_df.index,
                    open=ohlcv_df['open'],
                    high=ohlcv_df['high'],
                    low=ohlcv_df['low'],
                    close=ohlcv_df['close'],
                    name='OHLCV'
                )])

                # Fetch indicators
                indicators_query = f"""
                    SELECT timestamp, ema_20, ema_50, ema_200, bb_upper, bb_lower, vwap
                    FROM indicators
                    WHERE ticker = '{selected_ticker}' AND timeframe = '{selected_timeframe}'
                    ORDER BY timestamp
                """

                indicators_df = db_utils.postgres_to_df(indicators_query, use_local=use_local)

                if not indicators_df.empty:
                    indicators_df['timestamp'] = pd.to_datetime(indicators_df['timestamp'])
                    indicators_df.set_index('timestamp', inplace=True)

                    # Add EMAs
                    if 'ema_20' in indicators_df.columns:
                        fig.add_trace(go.Scatter(
                            x=indicators_df.index, y=indicators_df['ema_20'],
                            mode='lines', name='EMA 20', line=dict(color='blue', width=1)
                        ))

                    if 'ema_50' in indicators_df.columns:
                        fig.add_trace(go.Scatter(
                            x=indicators_df.index, y=indicators_df['ema_50'],
                            mode='lines', name='EMA 50', line=dict(color='orange', width=1)
                        ))

                    if 'ema_200' in indicators_df.columns:
                        fig.add_trace(go.Scatter(
                            x=indicators_df.index, y=indicators_df['ema_200'],
                            mode='lines', name='EMA 200', line=dict(color='red', width=1)
                        ))

                    # Add Bollinger Bands
                    if 'bb_upper' in indicators_df.columns and 'bb_lower' in indicators_df.columns:
                        fig.add_trace(go.Scatter(
                            x=indicators_df.index, y=indicators_df['bb_upper'],
                            mode='lines', name='BB Upper', line=dict(color='gray', width=1, dash='dash')
                        ))
                        fig.add_trace(go.Scatter(
                            x=indicators_df.index, y=indicators_df['bb_lower'],
                            mode='lines', name='BB Lower', line=dict(color='gray', width=1, dash='dash')
                        ))

                fig.update_layout(
                    title=f"{selected_ticker} - {selected_timeframe}",
                    xaxis_title="Date",
                    yaxis_title="Price",
                    height=600,
                    template="plotly_dark"
                )

                st.plotly_chart(fig, use_container_width=True)

                # Latest indicators
                st.subheader("Latest Technical Indicators")

                latest_indicators_query = f"""
                    SELECT *
                    FROM indicators
                    WHERE ticker = '{selected_ticker}' AND timeframe = '{selected_timeframe}'
                    ORDER BY timestamp DESC
                    LIMIT 1
                """

                latest_df = db_utils.postgres_to_df(latest_indicators_query, use_local=use_local)

                if not latest_df.empty:
                    # Display key indicators
                    col1, col2, col3, col4 = st.columns(4)

                    if 'rsi' in latest_df.columns:
                        col1.metric("RSI", f"{latest_df['rsi'].values[0]:.2f}")

                    if 'macd_line' in latest_df.columns:
                        col2.metric("MACD", f"{latest_df['macd_line'].values[0]:.2f}")

                    if 'overall_confluence_score' in latest_df.columns:
                        col3.metric("Confluence Score", f"{latest_df['overall_confluence_score'].values[0]:.2f}")

                    if 'setup_quality' in latest_df.columns:
                        col4.metric("Setup Quality", latest_df['setup_quality'].values[0])

                    # Full data
                    st.dataframe(latest_df.T, use_container_width=True)

            else:
                st.warning("No OHLCV data available for this ticker/timeframe")

    except Exception as e:
        st.error(f"Error loading ticker analysis: {e}")


# ============================================================================
# PAGE: TOP SETUPS
# ============================================================================
elif page == "Top Setups":
    st.header("Top Trading Setups")

    try:
        # Filters
        col1, col2, col3 = st.columns(3)

        with col1:
            quality_filter = st.selectbox(
                "Setup Quality",
                ["All", "excellent", "good", "moderate"]
            )

        with col2:
            direction_filter = st.selectbox(
                "Direction",
                ["All", "bullish", "bearish"]
            )

        with col3:
            limit = st.number_input("Number of Results", min_value=10, max_value=100, value=20)

        # Build query
        where_clauses = ["overall_confluence_score IS NOT NULL"]

        if quality_filter != "All":
            where_clauses.append(f"setup_quality = '{quality_filter}'")

        if direction_filter != "All":
            where_clauses.append(f"setup_direction = '{direction_filter}'")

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
                pattern_confluence_count,
                close
            FROM indicators
            INNER JOIN ohlcv USING (ticker, timeframe, timestamp)
            WHERE {where_str}
            ORDER BY overall_confluence_score DESC, timestamp DESC
            LIMIT {limit}
        """

        setups_df = db_utils.postgres_to_df(query, use_local=use_local)

        if not setups_df.empty:
            # Display results
            st.dataframe(
                setups_df.style.background_gradient(subset=['overall_confluence_score'], cmap='RdYlGn'),
                use_container_width=True
            )

            # Visualization
            st.subheader("Confluence Score Distribution")

            fig = px.histogram(
                setups_df,
                x='overall_confluence_score',
                color='setup_quality',
                nbins=20,
                title="Distribution of Confluence Scores"
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No setups found matching the criteria")

    except Exception as e:
        st.error(f"Error loading top setups: {e}")


# ============================================================================
# PAGE: PIPELINE STATUS
# ============================================================================
elif page == "Pipeline Status":
    st.header("Pipeline Execution Status")

    try:
        status_file = 'logs/pipeline_status.txt'

        if not st.button("Refresh Status"):
            pass

        # Read status file
        if os.path.exists(status_file):
            with open(status_file, 'r') as f:
                lines = f.readlines()[-50:]

            status_data = []
            for line in lines:
                parts = line.strip().split(' | ')
                if len(parts) >= 3:
                    status_data.append({
                        'Timestamp': parts[0],
                        'Phase': parts[1],
                        'Status': parts[2],
                        'Message': parts[3] if len(parts) > 3 else ''
                    })

            if status_data:
                status_df = pd.DataFrame(status_data)
                st.dataframe(status_df, use_container_width=True)

                # Summary
                st.subheader("Status Summary")

                completed = sum(1 for s in status_data if 'completed' in s['Status'].lower())
                running = sum(1 for s in status_data if 'running' in s['Status'].lower())
                failed = sum(1 for s in status_data if 'failed' in s['Status'].lower())

                col1, col2, col3 = st.columns(3)
                col1.metric("Completed", completed)
                col2.metric("Running", running)
                col3.metric("Failed", failed)

            else:
                st.info("No status entries found")

        else:
            st.warning("Pipeline status file not found. Run the pipeline first.")

    except Exception as e:
        st.error(f"Error loading pipeline status: {e}")


# ============================================================================
# PAGE: DATABASE STATS
# ============================================================================
elif page == "Database Stats":
    st.header("Database Statistics")

    try:
        # Table row counts
        st.subheader("Table Row Counts")

        tables = ['ohlcv', 'pivots', 'indicators']
        table_stats = []

        for table in tables:
            count_query = f"SELECT COUNT(*) FROM {table}"
            count = db_utils.execute_query(count_query, use_local=use_local)[0][0]
            table_stats.append({'Table': table, 'Rows': count})

        stats_df = pd.DataFrame(table_stats)
        st.dataframe(stats_df, use_container_width=True)

        # Bar chart
        fig = px.bar(stats_df, x='Table', y='Rows', title="Row Counts by Table")
        st.plotly_chart(fig, use_container_width=True)

        # Ticker distribution
        st.subheader("Data Distribution by Ticker")

        ticker_query = """
            SELECT ticker, COUNT(*) as bars
            FROM ohlcv
            GROUP BY ticker
            ORDER BY bars DESC
            LIMIT 20
        """

        ticker_df = db_utils.postgres_to_df(ticker_query, use_local=use_local)

        if not ticker_df.empty:
            fig = px.bar(ticker_df, x='ticker', y='bars', title="Top 20 Tickers by Bar Count")
            st.plotly_chart(fig, use_container_width=True)

        # Timeframe distribution
        st.subheader("Data Distribution by Timeframe")

        timeframe_query = """
            SELECT timeframe, COUNT(*) as bars
            FROM ohlcv
            GROUP BY timeframe
            ORDER BY bars DESC
        """

        timeframe_df = db_utils.postgres_to_df(timeframe_query, use_local=use_local)

        if not timeframe_df.empty:
            fig = px.pie(timeframe_df, names='timeframe', values='bars', title="Bar Count by Timeframe")
            st.plotly_chart(fig, use_container_width=True)

    except Exception as e:
        st.error(f"Error loading database stats: {e}")


# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("### About")
st.sidebar.info(
    "Trading Analysis System v1.0\n\n"
    "This dashboard provides real-time insights into technical analysis "
    "data across multiple timeframes and indicators."
)
