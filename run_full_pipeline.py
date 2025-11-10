"""
Full Pipeline Orchestrator
Runs all phases of the trading analysis pipeline in sequence
"""

import sys
import os
import argparse
import time
import logging
from datetime import datetime

# Configure logging
log_dir = 'logs'
os.makedirs(log_dir, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'{log_dir}/pipeline_progress.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Import phase modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from berechnungen_db import (
    find_pivots_db as phase1_1,
    analyze_trend_and_pivots_db as phase1_2,
    phase2_indicators_db as phase2,
    phase3_confluence_db as phase3
)


def write_status_file(phase: str, status: str, message: str = ""):
    """
    Write pipeline status to file

    Args:
        phase: Current phase (e.g., "Phase 1.1")
        status: Status (running, completed, failed)
        message: Additional message
    """
    status_file = 'logs/pipeline_status.txt'
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    with open(status_file, 'a') as f:
        f.write(f"{timestamp} | {phase} | {status} | {message}\n")


def run_phase_1_1(config_file: str, use_local: bool, full_recalc: bool) -> bool:
    """
    Run Phase 1.1: Pivot Detection

    Returns:
        True if successful, False otherwise
    """
    logger.info("=" * 80)
    logger.info("STARTING PHASE 1.1: PIVOT DETECTION")
    logger.info("=" * 80)

    write_status_file("Phase 1.1", "running", "Pivot Detection")

    try:
        start_time = time.time()
        phase1_1.run_phase_1_1(
            config_file=config_file,
            use_local=use_local,
            full_recalc=full_recalc
        )
        elapsed = time.time() - start_time

        logger.info(f"Phase 1.1 completed in {elapsed/60:.1f} minutes")
        write_status_file("Phase 1.1", "completed", f"Duration: {elapsed/60:.1f} min")
        return True

    except Exception as e:
        logger.error(f"Phase 1.1 failed: {e}")
        write_status_file("Phase 1.1", "failed", str(e))
        return False


def run_phase_1_2(config_file: str, use_local: bool) -> bool:
    """
    Run Phase 1.2: Trend Analysis

    Returns:
        True if successful, False otherwise
    """
    logger.info("=" * 80)
    logger.info("STARTING PHASE 1.2: TREND ANALYSIS")
    logger.info("=" * 80)

    write_status_file("Phase 1.2", "running", "Trend Analysis and Major Pivots")

    try:
        start_time = time.time()
        phase1_2.run_phase_1_2(
            config_file=config_file,
            use_local=use_local
        )
        elapsed = time.time() - start_time

        logger.info(f"Phase 1.2 completed in {elapsed/60:.1f} minutes")
        write_status_file("Phase 1.2", "completed", f"Duration: {elapsed/60:.1f} min")
        return True

    except Exception as e:
        logger.error(f"Phase 1.2 failed: {e}")
        write_status_file("Phase 1.2", "failed", str(e))
        return False


def run_phase_2(config_file: str, use_local: bool, full_recalc: bool, workers: int) -> bool:
    """
    Run Phase 2: Technical Indicators (with multiprocessing)

    Returns:
        True if successful, False otherwise
    """
    logger.info("=" * 80)
    logger.info("STARTING PHASE 2: TECHNICAL INDICATORS (MULTIPROCESSING)")
    logger.info("=" * 80)

    write_status_file("Phase 2", "running", f"Technical Indicators (Workers: {workers})")

    try:
        start_time = time.time()
        phase2.run_phase_2(
            config_file=config_file,
            use_local=use_local,
            full_recalc=full_recalc,
            workers=workers
        )
        elapsed = time.time() - start_time

        logger.info(f"Phase 2 completed in {elapsed/60:.1f} minutes ({elapsed/3600:.2f} hours)")
        write_status_file("Phase 2", "completed", f"Duration: {elapsed/60:.1f} min")
        return True

    except Exception as e:
        logger.error(f"Phase 2 failed: {e}")
        write_status_file("Phase 2", "failed", str(e))
        return False


def run_phase_3(config_file: str, use_local: bool) -> bool:
    """
    Run Phase 3: Confluence Analysis

    Returns:
        True if successful, False otherwise
    """
    logger.info("=" * 80)
    logger.info("STARTING PHASE 3: CONFLUENCE ANALYSIS")
    logger.info("=" * 80)

    write_status_file("Phase 3", "running", "Confluence Analysis")

    try:
        start_time = time.time()
        phase3.run_phase_3(
            config_file=config_file,
            use_local=use_local
        )
        elapsed = time.time() - start_time

        logger.info(f"Phase 3 completed in {elapsed/60:.1f} minutes")
        write_status_file("Phase 3", "completed", f"Duration: {elapsed/60:.1f} min")
        return True

    except Exception as e:
        logger.error(f"Phase 3 failed: {e}")
        write_status_file("Phase 3", "failed", str(e))
        return False


def run_full_pipeline(config_file: str = 'config_top10.csv',
                     use_local: bool = False,
                     full_recalc: bool = False,
                     workers: int = None,
                     skip_phases: list = None):
    """
    Run the complete trading analysis pipeline

    Args:
        config_file: CSV file with ticker/timeframe combinations
        use_local: Use local database
        full_recalc: Full recalculation vs incremental
        workers: Number of worker processes for Phase 2
        skip_phases: List of phases to skip (e.g., ['1.1', '1.2'])
    """
    if skip_phases is None:
        skip_phases = []

    pipeline_start = time.time()

    logger.info("=" * 80)
    logger.info("TRADING ANALYSIS PIPELINE - FULL RUN")
    logger.info("=" * 80)
    logger.info(f"Config file: {config_file}")
    logger.info(f"Database: {'Local' if use_local else 'Remote'}")
    logger.info(f"Mode: {'Full recalculation' if full_recalc else 'Incremental update'}")
    logger.info(f"Workers: {workers if workers else 'Auto-detect'}")
    logger.info(f"Skip phases: {skip_phases if skip_phases else 'None'}")
    logger.info("=" * 80)

    write_status_file("Pipeline", "started", f"Config: {config_file}")

    # Track phase results
    results = {}

    # Phase 1.1: Pivot Detection
    if '1.1' not in skip_phases:
        results['1.1'] = run_phase_1_1(config_file, use_local, full_recalc)
        if not results['1.1']:
            logger.error("Phase 1.1 failed. Stopping pipeline.")
            write_status_file("Pipeline", "failed", "Phase 1.1 failed")
            return
    else:
        logger.info("Skipping Phase 1.1 (Pivot Detection)")
        results['1.1'] = None

    # Phase 1.2: Trend Analysis
    if '1.2' not in skip_phases:
        results['1.2'] = run_phase_1_2(config_file, use_local)
        if not results['1.2']:
            logger.error("Phase 1.2 failed. Stopping pipeline.")
            write_status_file("Pipeline", "failed", "Phase 1.2 failed")
            return
    else:
        logger.info("Skipping Phase 1.2 (Trend Analysis)")
        results['1.2'] = None

    # Phase 2: Technical Indicators (Multiprocessing)
    if '2' not in skip_phases:
        results['2'] = run_phase_2(config_file, use_local, full_recalc, workers)
        if not results['2']:
            logger.error("Phase 2 failed. Stopping pipeline.")
            write_status_file("Pipeline", "failed", "Phase 2 failed")
            return
    else:
        logger.info("Skipping Phase 2 (Technical Indicators)")
        results['2'] = None

    # Phase 3: Confluence Analysis
    if '3' not in skip_phases:
        results['3'] = run_phase_3(config_file, use_local)
        if not results['3']:
            logger.error("Phase 3 failed. Stopping pipeline.")
            write_status_file("Pipeline", "failed", "Phase 3 failed")
            return
    else:
        logger.info("Skipping Phase 3 (Confluence Analysis)")
        results['3'] = None

    # Pipeline complete
    total_time = time.time() - pipeline_start

    logger.info("=" * 80)
    logger.info("PIPELINE COMPLETE!")
    logger.info("=" * 80)
    logger.info(f"Total duration: {total_time/60:.1f} minutes ({total_time/3600:.2f} hours)")
    logger.info("Phase results:")
    for phase, result in results.items():
        status = "Success" if result else ("Skipped" if result is None else "Failed")
        logger.info(f"  Phase {phase}: {status}")
    logger.info("=" * 80)

    write_status_file("Pipeline", "completed", f"Total duration: {total_time/60:.1f} min")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description='Full Trading Analysis Pipeline',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run full pipeline with default config (Top 10)
  python run_full_pipeline.py

  # Run with full S&P 500 config
  python run_full_pipeline.py --config config.csv

  # Run with local database
  python run_full_pipeline.py --local

  # Full recalculation
  python run_full_pipeline.py --full

  # Specify number of workers for Phase 2
  python run_full_pipeline.py --workers 8

  # Skip certain phases
  python run_full_pipeline.py --skip 1.1 1.2

  # Incremental update with 4 workers
  python run_full_pipeline.py --workers 4
        """
    )

    parser.add_argument('--config', default='config_top10.csv',
                       help='Config file path (default: config_top10.csv)')
    parser.add_argument('--local', action='store_true',
                       help='Use local database instead of remote')
    parser.add_argument('--full', action='store_true',
                       help='Full recalculation (default: incremental)')
    parser.add_argument('--workers', type=int, default=None,
                       help='Number of worker processes for Phase 2 (default: auto-detect)')
    parser.add_argument('--skip', nargs='+', default=[],
                       help='Phases to skip (e.g., --skip 1.1 1.2)')

    args = parser.parse_args()

    run_full_pipeline(
        config_file=args.config,
        use_local=args.local,
        full_recalc=args.full,
        workers=args.workers,
        skip_phases=args.skip
    )
