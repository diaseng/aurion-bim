"""
Pytest configuration for Aurion tests
"""

import sys
from pathlib import Path

# Add libs directory to Python path for aurion_core imports
PROJECT_ROOT = Path(__file__).parent
LIBS_DIR = PROJECT_ROOT / "libs"
if str(LIBS_DIR) not in sys.path:
    sys.path.insert(0, str(LIBS_DIR))