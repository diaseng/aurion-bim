#!/usr/bin/env python3
from pathlib import Path
from tools.scaffold_engine import scaffold_engine

workspace = Path(__file__).parent
engines = [
    'vulcano', 'netuno', 'jupiter', 'apolo', 'flora', 'naiade',
    'lares', 'stadium', 'topos', 'hermes', 'mercurio', 'minerva'
]

for engine in engines:
    scaffold_engine(workspace, engine, '1.0.0')
