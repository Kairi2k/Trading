"""
System Setup Verification Script
Checks all dependencies and system requirements
"""

import sys
import os


def check_python_version():
    """Check Python version"""
    print("Checking Python version...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"✓ Python {version.major}.{version.minor}.{version.micro} (OK)")
        return True
    else:
        print(f"✗ Python {version.major}.{version.minor}.{version.micro} (Need 3.8+)")
        return False


def check_dependencies():
    """Check required Python packages"""
    print("\nChecking dependencies...")

    required = {
        'pandas': 'pandas',
        'numpy': 'numpy',
        'scipy': 'scipy',
        'psycopg2': 'psycopg2',
        'sklearn': 'scikit-learn',
        'yfinance': 'yfinance',
        'flask': 'flask',
        'streamlit': 'streamlit',
        'plotly': 'plotly',
        'matplotlib': 'matplotlib'
    }

    all_ok = True

    for module, package in required.items():
        try:
            __import__(module)
            print(f"✓ {package}")
        except ImportError:
            print(f"✗ {package} (Missing)")
            all_ok = False

    return all_ok


def check_database_connection():
    """Check database connectivity"""
    print("\nChecking database connection...")

    try:
        import db_utils

        # Test remote connection
        result = db_utils.test_connection(use_local=False)
        if result:
            print("✓ Remote database connection")
        else:
            print("✗ Remote database connection (Failed)")
            return False

        # Test local connection (optional)
        try:
            result = db_utils.test_connection(use_local=True)
            if result:
                print("✓ Local database connection")
            else:
                print("⚠ Local database connection (Not configured)")
        except:
            print("⚠ Local database connection (Not available)")

        return True

    except Exception as e:
        print(f"✗ Database connection failed: {e}")
        return False


def check_directory_structure():
    """Check required directories"""
    print("\nChecking directory structure...")

    required_dirs = [
        'berechnungen_db',
        'berechnungen_py',
        'logs',
        'data'
    ]

    all_ok = True

    for dir_name in required_dirs:
        if os.path.exists(dir_name):
            print(f"✓ {dir_name}/")
        else:
            print(f"✗ {dir_name}/ (Missing)")
            all_ok = False

    return all_ok


def check_config_files():
    """Check configuration files"""
    print("\nChecking configuration files...")

    required_files = [
        'config_top10.csv',
        'config.csv',
        'db_utils.py'
    ]

    all_ok = True

    for file_name in required_files:
        if os.path.exists(file_name):
            print(f"✓ {file_name}")
        else:
            print(f"✗ {file_name} (Missing)")
            all_ok = False

    return all_ok


def check_multiprocessing():
    """Check multiprocessing capability"""
    print("\nChecking multiprocessing...")

    try:
        from multiprocessing import cpu_count
        count = cpu_count()
        print(f"✓ CPU cores available: {count}")
        return True
    except Exception as e:
        print(f"✗ Multiprocessing check failed: {e}")
        return False


def main():
    """Run all checks"""
    print("=" * 60)
    print("Trading Analysis System - Setup Verification")
    print("=" * 60)

    results = {
        'Python Version': check_python_version(),
        'Dependencies': check_dependencies(),
        'Database': check_database_connection(),
        'Directory Structure': check_directory_structure(),
        'Config Files': check_config_files(),
        'Multiprocessing': check_multiprocessing()
    }

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    all_passed = all(results.values())

    for check, status in results.items():
        status_str = "✓ PASS" if status else "✗ FAIL"
        print(f"{check:<25} {status_str}")

    print("=" * 60)

    if all_passed:
        print("\n✓ All checks passed! System is ready.")
        return 0
    else:
        print("\n✗ Some checks failed. Please fix the issues above.")
        return 1


if __name__ == '__main__':
    sys.exit(main())
