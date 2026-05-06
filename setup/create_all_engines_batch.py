#!/usr/bin/env python3
"""Create all remaining engines from template."""
from pathlib import Path

def create_engines():
    """Create all engines."""
    template_path = Path("apps/_template/engine_template_app.py")
    if not template_path.exists():
        print(f"Error: template not found at {template_path}")
        return False
    
    template = template_path.read_text(encoding="utf-8")
    
    # Engines to create (11 remaining after saturno and vulcano)
    engines = [
        "netuno", "jupiter", "apolo", "flora", "naiade",
        "lares", "stadium", "topos", "hermes", "mercurio", "minerva"
    ]
    
    count = 0
    for name in engines:
        dest_dir = Path("apps") / name
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        # Replace placeholders
        content = template.replace('ENGINE_NAME = "ENGINE_NAME"', f'ENGINE_NAME = "{name}"')
        content = content.replace('VERSION = "VERSION"', 'VERSION = "1.0.0"')
        
        # Write files
        app_file = dest_dir / f"engine_{name}_app.py"
        app_file.write_text(content, encoding="utf-8")
        
        init_file = dest_dir / "__init__.py"
        init_file.write_text(f"# {name} engine\n", encoding="utf-8")
        
        print(f"✓ {name} created")
        count += 1
    
    return count == len(engines)

if __name__ == "__main__":
    success = create_engines()
    if success:
        print("\n✓ All engines created successfully!")
    else:
        print("\nError: Not all engines created")
