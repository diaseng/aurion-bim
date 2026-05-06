#!/usr/bin/env python3
"""Final batch create of all remaining engines."""
from pathlib import Path

# Read template
template_file = Path(__file__).parent / "apps" / "_template" / "engine_template_app.py"
template = template_file.read_text(encoding="utf-8")

#All remaining engines
engines = ["apolo", "flora", "naiade", "lares", "stadium", "topos", "hermes", "mercurio", "minerva"]

for name in engines:
    dest_dir = Path(__file__).parent / "apps" / name
    dest_dir.mkdir(parents=True, exist_ok=True)
    
    content = template.replace('ENGINE_NAME = "ENGINE_NAME"', f'ENGINE_NAME = "{name}"')
    content = content.replace('VERSION = "VERSION"', 'VERSION = "1.0.0"')
    
    (dest_dir / f"engine_{name}_app.py").write_text(content, encoding="utf-8")
    (dest_dir / "__init__.py").write_text(f"# {name}\n", encoding="utf-8")
    
    print(f"✓ {name}")

print(f"\n✓ Created all {len(engines)} remaining engines!")
