#!/usr/bin/env python3
"""
Scaffold generator for Aurion engine modules.

Usage:
    python tools/scaffold_engine.py --name saturno
    python tools/scaffold_engine.py --names saturno,vulcano,netuno
"""
import argparse
import sys
from pathlib import Path


def scaffold_engine(workspace: Path, name: str, version: str) -> bool:
    """Scaffold a single engine."""
    name = name.lower()
    # Prefer new engine template location, fallback to legacy _template
    template = workspace / "apps" / "_engine_template" / "engine_app.py"
    if not template.exists():
        template = workspace / "apps" / "_template" / "engine_template_app.py"
    if not template.exists():
        print(f"ERROR: template not found at {template}")
        return False

    dest_dir = workspace / "apps" / name
    dest_dir.mkdir(parents=True, exist_ok=True)
    engine_file = dest_dir / f"engine_{name}_app.py"

    # Read template
    text = template.read_text(encoding="utf-8")
    
    # Replace placeholders
    text = text.replace('ENGINE_NAME = "ENGINE_NAME"', f'ENGINE_NAME = "{name}"')
    text = text.replace('VERSION = "VERSION"', f'VERSION = "{version}"')
    
    # Write engine file
    engine_file.write_text(text, encoding="utf-8")

    # Create __init__.py
    init_file = dest_dir / "__init__.py"
    if not init_file.exists():
        init_file.write_text(f"# Package for {name} engine\n")

    print(f"✓ Engine '{name}' scaffolded at {dest_dir}")
    print(f"  Run with: uvicorn apps.{name}.engine_{name}_app:app --reload --port 800X")
    return True


def main():
    parser = argparse.ArgumentParser(description="Scaffold Aurion engine modules")
    parser.add_argument("--name", help="Single engine name (e.g. saturno)")
    parser.add_argument("--names", help="Multiple engine names comma-separated (e.g. saturno,vulcano,netuno)")
    parser.add_argument("--version", default="1.0.0", help="Initial version string (default: 1.0.0)")
    args = parser.parse_args()

    workspace = Path(__file__).parent.parent
    names = []
    
    if args.name:
        names = [args.name]
    elif args.names:
        names = [n.strip() for n in args.names.split(",")]
    else:
        parser.print_help()
        sys.exit(1)

    failed = []
    for name in names:
        if not scaffold_engine(workspace, name, args.version):
            failed.append(name)

    if failed:
        print(f"\nERROR: Failed to scaffold: {', '.join(failed)}")
        sys.exit(1)
    
    print(f"\n✓ All {len(names)} engine(s) scaffolded successfully!")


if __name__ == "__main__":
    main()

