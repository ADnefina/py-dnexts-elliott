import sys
from pathlib import Path


STRUCTURES_TEST_DIR = Path(__file__).resolve().parents[1]
if str(STRUCTURES_TEST_DIR) not in sys.path:
    sys.path.insert(0, str(STRUCTURES_TEST_DIR))
