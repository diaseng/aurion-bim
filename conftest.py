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

import os as _os


def _gh_escape(text):
    return (str(text).replace("%", "%25").replace("\r", "%0D")
            .replace("\n", "%0A"))


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    """CI observability only: surface failing nodeids as a GitHub
    annotation so failures are readable without log access.
    Does not change exit status or test selection."""
    if _os.environ.get("GITHUB_ACTIONS") != "true" or exitstatus == 0:
        return
    lines = []
    for kind in ("failed", "error"):
        for rep in terminalreporter.stats.get(kind, []):
            lines.append(f"{kind}: {rep.nodeid}")
            longrepr = getattr(rep, "longrepr", None)
            if longrepr is not None:
                lines.append(str(longrepr)[-1200:])
    if lines:
        print("::error title=pytest failures::"
              + _gh_escape("\n".join(lines[:80])[-6000:]))
