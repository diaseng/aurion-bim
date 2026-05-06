"""Vulcano storage helpers."""
from pathlib import Path
import os

try:
    from aurion_core import engine_root, artifacts_dir
except ImportError:
    # Fallback if aurion_core not in path
    def engine_root(name: str) -> Path:
        aurion = os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data"))
        return Path(aurion) / name

    def artifacts_dir(name: str) -> Path:
        return engine_root(name) / "artifacts"


def get_engine_dir() -> Path:
    """Get vulcano engine root directory."""
    return engine_root("vulcano")


def get_artifacts_dir() -> Path:
    """Get vulcano artifacts directory."""
    return artifacts_dir("vulcano")
