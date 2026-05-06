#!/usr/bin/env python3
"""Batch create all engines."""
from pathlib import Path

# Read template
template_path = Path(__file__).parent / "apps" / "_template" / "engine_template_app.py"
template_text = template_path.read_text(encoding="utf-8")

# Engines to create (excluding saturno and vulcano which already exist)
engines = [
    'netuno', 'jupiter', 'apolo', 'flora', 'naiade',
    'lares', 'stadium', 'topos', 'hermes', 'mercurio', 'minerva'
]

apps_root = Path(__file__).parent / "apps"

for engine in engines:
    dest_dir = apps_root / engine
    dest_dir.mkdir(parents=True, exist_ok=True)
    
    # Replace placeholders
    text = template_text.replace('ENGINE_NAME = "ENGINE_NAME"', f'ENGINE_NAME = "{engine}"')
    text = text.replace('VERSION = "VERSION"', f'VERSION = "1.0.0"')
    
    # Write engine file
    engine_file = dest_dir / f"engine_{engine}_app.py"
    engine_file.write_text(text, encoding="utf-8")
    
    # Write __init__.py
    init_file = dest_dir / "__init__.py"
    init_file.write_text(f"# Package for {engine} engine\n", encoding="utf-8")
    
    print(f"✓ {engine}")

print("\n✓ All engines created!")
