"""
Test Suite for Trading Analysis System
Validates database connections, multiprocessing, and core functionality
"""

import unittest
import sys
import os
import pandas as pd
import numpy as np
from multiprocessing import cpu_count

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import db_utils


class TestDatabaseConnection(unittest.TestCase):
    """Test database connectivity"""

    def test_remote_connection(self):
        """Test connection to remote database"""
        try:
            result = db_utils.test_connection(use_local=False)
            self.assertTrue(result, "Remote database connection failed")
        except Exception as e:
            self.fail(f"Remote connection test failed: {e}")

    def test_local_connection(self):
        """Test connection to local database"""
        try:
            result = db_utils.test_connection(use_local=True)
            self.assertTrue(result, "Local database connection failed")
        except Exception as e:
            # Local DB might not exist, that's okay
            self.skipTest(f"Local database not available: {e}")

    def test_connection_pool(self):
        """Test connection pool initialization"""
        try:
            db_utils.init_connection_pool(use_local=False)
            self.assertIsNotNone(db_utils._connection_pool)
            db_utils.close_connection_pool(use_local=False)
        except Exception as e:
            self.fail(f"Connection pool test failed: {e}")


class TestDatabaseOperations(unittest.TestCase):
    """Test database operations"""

    @classmethod
    def setUpClass(cls):
        """Initialize database connection"""
        db_utils.init_connection_pool(use_local=False)
        db_utils.create_tables(use_local=False)

    @classmethod
    def tearDownClass(cls):
        """Close database connection"""
        db_utils.close_connection_pool(use_local=False)

    def test_create_tables(self):
        """Test table creation"""
        try:
            db_utils.create_tables(use_local=False)
            # Check if tables exist
            tables = ['ohlcv', 'pivots', 'indicators']
            for table in tables:
                query = f"""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables
                        WHERE table_name = '{table}'
                    )
                """
                result = db_utils.execute_query(query, use_local=False)
                self.assertTrue(result[0][0], f"Table {table} does not exist")
        except Exception as e:
            self.fail(f"Table creation test failed: {e}")

    def test_get_existing_columns(self):
        """Test column listing"""
        try:
            columns = db_utils.get_existing_columns('ohlcv', use_local=False)
            self.assertIsInstance(columns, list)
            self.assertIn('ticker', columns)
            self.assertIn('timestamp', columns)
        except Exception as e:
            self.fail(f"Column listing test failed: {e}")

    def test_add_columns_if_missing(self):
        """Test column addition"""
        try:
            test_columns = {
                'test_column_1': 'DOUBLE PRECISION',
                'test_column_2': 'TEXT'
            }
            db_utils.add_columns_if_missing('indicators', test_columns, use_local=False)

            # Verify columns were added
            columns = db_utils.get_existing_columns('indicators', use_local=False)
            self.assertIn('test_column_1', columns)
            self.assertIn('test_column_2', columns)
        except Exception as e:
            self.fail(f"Column addition test failed: {e}")


class TestIndicatorModules(unittest.TestCase):
    """Test technical indicator modules"""

    def setUp(self):
        """Create test DataFrame"""
        np.random.seed(42)
        self.test_df = pd.DataFrame({
            'open': [100 + i + np.random.randn() for i in range(100)],
            'high': [105 + i + np.random.randn() for i in range(100)],
            'low': [95 + i + np.random.randn() for i in range(100)],
            'close': [100 + i + np.random.randn() for i in range(100)],
            'volume': [1000000 + np.random.randint(-100000, 100000) for _ in range(100)]
        })

    def test_ema_module(self):
        """Test EMA calculation"""
        try:
            from berechnungen_py import add_emas
            result = add_emas.calculate(self.test_df.copy())
            self.assertIn('ema_5', result.columns)
            self.assertIn('ema_20', result.columns)
            self.assertIn('ema_50', result.columns)
        except Exception as e:
            self.fail(f"EMA module test failed: {e}")

    def test_bollinger_bands_module(self):
        """Test Bollinger Bands calculation"""
        try:
            from berechnungen_py import add_bollinger_bands
            result = add_bollinger_bands.calculate(self.test_df.copy())
            self.assertIn('bb_upper', result.columns)
            self.assertIn('bb_middle', result.columns)
            self.assertIn('bb_lower', result.columns)
        except Exception as e:
            self.fail(f"Bollinger Bands module test failed: {e}")

    def test_rsi_module(self):
        """Test RSI calculation"""
        try:
            from berechnungen_py import add_rsi
            result = add_rsi.calculate(self.test_df.copy())
            self.assertIn('rsi', result.columns)
            # Check RSI values are between 0 and 100
            rsi_values = result['rsi'].dropna()
            self.assertTrue(all(0 <= val <= 100 for val in rsi_values))
        except Exception as e:
            self.fail(f"RSI module test failed: {e}")


class TestMultiprocessing(unittest.TestCase):
    """Test multiprocessing functionality"""

    def test_cpu_count_detection(self):
        """Test CPU count detection"""
        count = cpu_count()
        self.assertGreater(count, 0)
        self.assertIsInstance(count, int)

    def test_process_pool_executor(self):
        """Test ProcessPoolExecutor"""
        try:
            from concurrent.futures import ProcessPoolExecutor
            import time

            def worker_function(x):
                time.sleep(0.1)
                return x * 2

            with ProcessPoolExecutor(max_workers=2) as executor:
                futures = [executor.submit(worker_function, i) for i in range(5)]
                results = [f.result() for f in futures]

            self.assertEqual(results, [0, 2, 4, 6, 8])
        except Exception as e:
            self.fail(f"ProcessPoolExecutor test failed: {e}")


class TestLineStorage(unittest.TestCase):
    """Test line storage system (slope/intercept)"""

    def test_line_calculation(self):
        """Test line calculation from slope/intercept"""
        slope = 0.5
        intercept = 100

        # Calculate y values
        x = np.array([0, 10, 20, 30, 40])
        y = slope * x + intercept

        expected = np.array([100, 105, 110, 115, 120])
        np.testing.assert_array_almost_equal(y, expected)

    def test_regression_storage(self):
        """Test regression line storage"""
        from berechnungen_py import regression_channels

        test_df = pd.DataFrame({
            'close': [100 + i * 0.5 + np.random.randn() for i in range(100)]
        })

        result = regression_channels.calculate(test_df)

        self.assertIn('regression_slope', result.columns)
        self.assertIn('regression_intercept', result.columns)

        # Verify line can be reconstructed
        self.assertIsNotNone(result['regression_slope'].iloc[-1])
        self.assertIsNotNone(result['regression_intercept'].iloc[-1])


class TestPerformance(unittest.TestCase):
    """Test performance benchmarks"""

    def test_indicator_calculation_speed(self):
        """Test indicator calculation performance"""
        import time

        # Create large test dataset
        test_df = pd.DataFrame({
            'close': [100 + i + np.random.randn() for i in range(1000)],
            'high': [105 + i + np.random.randn() for i in range(1000)],
            'low': [95 + i + np.random.randn() for i in range(1000)],
            'volume': [1000000 + np.random.randint(-100000, 100000) for _ in range(1000)]
        })

        from berechnungen_py import add_emas

        start = time.time()
        result = add_emas.calculate(test_df)
        elapsed = time.time() - start

        # Should complete in less than 1 second
        self.assertLess(elapsed, 1.0, f"EMA calculation too slow: {elapsed:.2f}s")


def run_tests():
    """Run all tests"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestDatabaseConnection))
    suite.addTests(loader.loadTestsFromTestCase(TestDatabaseOperations))
    suite.addTests(loader.loadTestsFromTestCase(TestIndicatorModules))
    suite.addTests(loader.loadTestsFromTestCase(TestMultiprocessing))
    suite.addTests(loader.loadTestsFromTestCase(TestLineStorage))
    suite.addTests(loader.loadTestsFromTestCase(TestPerformance))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
