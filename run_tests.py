import os
import sys

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, ROOT_DIR)

from tests.test_suite import run_tests

result = run_tests()

sys.exit(0 if result.wasSuccessful() else 1)
