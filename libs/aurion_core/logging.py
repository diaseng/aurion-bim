"""
aurion_core.logging: Minimal logging utilities for Aurion engines.
"""
from datetime import datetime


def log(msg: str, prefix: str = "AURION") -> None:
    """
    Simple logging function with timestamp and prefix.
    
    Args:
        msg: Message to log
        prefix: Prefix for the log message (default: "AURION")
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    print(f"[{now}] [{prefix}] {msg}")
