#!/usr/bin/env python3
"""
Standardizes /info and /capabilities endpoints across all engines.

Requirements:
- GET /{engine}/info returns: service, version, ts, data_dir, jobs_dir, artifacts_dir
- GET /{engine}/capabilities returns routes list including /info
"""

import re
from pathlib import Path

# List of main engine apps (excluding template, vesta versions, and backups)
ENGINES = [
    "apolo",
    "flora", 
    "hermes",
    "jupiter",
    "lares",
    "mercurio",
    "minerva",
    "naiade",
    "netuno",
    "saturno",
    "stadium",
    "topos",
    "vulcano",
]

VESTA_FILES = [
    "apps/vesta/engine_vesta_app.py"
]

APPS_DIR = Path(__file__).parent / "apps"

def check_info_in_routes(engine: str, file_path: Path) -> bool:
    """Check if /{engine}/info is in the routes list."""
    content = file_path.read_text(encoding='utf-8')
    # Look for routes list containing engine_name/info pattern
    pattern = rf'f"/{{{1}ENGINE_NAME{1}}}/info \(GET\)"'
    return bool(re.search(pattern.replace("{1}", "{"), content))

def analyze_engines():
    """Analyze all engine files."""
    print("=" * 70)
    print("ENGINE ENDPOINT ANALYSIS")
    print("=" * 70)
    
    for engine in ENGINES:
        file_path = APPS_DIR / engine / f"engine_{engine}_app.py"
        if not file_path.exists():
            print(f"❌ {engine:12} - FILE NOT FOUND: {file_path}")
            continue
        
        content = file_path.read_text(encoding='utf-8')
        
        # Check for /info endpoint
        has_info = bool(re.search(rf'@app\.get\(f"/{{{1}ENGINE_NAME{1}}}/info"\)'.replace("{1}", "{"), content))
        
        # Check for /capabilities endpoint
        has_capabilities = bool(re.search(rf'@app\.get\(f"/{{{1}ENGINE_NAME{1}}}/capabilities"\)'.replace("{1}", "{"), content))
        
        # Check if /info is in routes
        has_info_in_routes = check_info_in_routes(engine, file_path)
        
        status = "✅" if (has_info and has_capabilities and has_info_in_routes) else "⚠️"
        print(f"{status} {engine:12} - info:{has_info}  capabilities:{has_capabilities}  info_in_routes:{has_info_in_routes}")
    
    print("\n" + "=" * 70)
    print("VESTA ANALYSIS")
    print("=" * 70)
    
    for vesta_file in VESTA_FILES:
        file_path = APPS_DIR.parent / vesta_file
        if not file_path.exists():
            print(f"❌ VESTA - FILE NOT FOUND: {file_path}")
            continue
        
        content = file_path.read_text(encoding='utf-8')
        
        # Check for /vesta/info endpoint
        has_info = bool(re.search(r'@app\.get\("/vesta/info"\)', content))
        
        # Check for /vesta/capabilities endpoint
        has_capabilities = bool(re.search(r'@app\.get\("/vesta/capabilities"\)', content))
        
        # Check if /vesta/info is in routes
        has_info_in_routes = bool(re.search(r'"/vesta/info \(GET\)"', content))
        
        status = "✅" if (has_info and has_capabilities and has_info_in_routes) else "⚠️"
        print(f"{status} vesta         - info:{has_info}  capabilities:{has_capabilities}  info_in_routes:{has_info_in_routes}")

if __name__ == "__main__":
    analyze_engines()
