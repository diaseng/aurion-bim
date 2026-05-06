from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
TEXTURE_ROOT = ROOT / "catalog" / "texture_sets"
MATERIAL_PROFILE_ROOT = ROOT / "catalog" / "material_profiles"
REPORT_PATH = ROOT / "docs" / "reports" / "texture_library_report.json"

MATERIALS: List[Dict[str, Any]] = [
    {"material_id": "concrete_structural_gray", "label": "Concreto Estrutural", "base": "#9da3aa", "accent": "#7a8086", "finish": "rough", "disciplines": ["structural", "vesta"], "abnt_hints": ["NBR 6118", "NBR 15575"]},
    {"material_id": "mortar_argamassa_base", "label": "Argamassa Base", "base": "#d8cec0", "accent": "#c5b9aa", "finish": "matte", "disciplines": ["vesta"], "abnt_hints": ["NBR 13749"]},
    {"material_id": "ceramic_block_masonry", "label": "Bloco Ceramico", "base": "#c98d5e", "accent": "#9a6640", "finish": "rough", "disciplines": ["vesta"], "abnt_hints": ["NBR 15270", "NBR 15575"]},
    {"material_id": "drywall_panel_standard", "label": "Drywall Standard", "base": "#e8e4dc", "accent": "#d4cec4", "finish": "matte", "disciplines": ["vesta", "interior"], "abnt_hints": ["NBR 15758"]},
    {"material_id": "wood_joinery_oak", "label": "Madeira Oak", "base": "#b8834f", "accent": "#8d6438", "finish": "satin", "disciplines": ["interior", "vesta"], "abnt_hints": ["NBR 7190"]},
    {"material_id": "aluminum_brushed", "label": "Aluminio Escovado", "base": "#b8c0c7", "accent": "#8c959d", "finish": "semi_gloss", "disciplines": ["vesta", "interior"], "abnt_hints": ["NBR 10821"]},
    {"material_id": "glass_clear_tempered", "label": "Vidro Claro", "base": "#9ed0df", "accent": "#72adc2", "finish": "gloss", "disciplines": ["vesta"], "abnt_hints": ["NBR 7199"]},
    {"material_id": "steel_protected_dark", "label": "Aco Protegido", "base": "#6b7278", "accent": "#454c52", "finish": "semi_gloss", "disciplines": ["structural", "electrical"], "abnt_hints": ["NBR 8800"]},
    {"material_id": "ceramic_tile_white", "label": "Ceramica Branca", "base": "#f1efea", "accent": "#d8d2c8", "finish": "gloss", "disciplines": ["interior", "hydraulic"], "abnt_hints": ["NBR 13753"]},
    {"material_id": "porcelain_polished", "label": "Porcelanato", "base": "#ddd7ce", "accent": "#b8b1a7", "finish": "polished", "disciplines": ["interior", "vesta"], "abnt_hints": ["NBR 15463"]},
    {"material_id": "stone_granite_gray", "label": "Granito Cinza", "base": "#8b8f93", "accent": "#5c6166", "finish": "semi_gloss", "disciplines": ["interior", "vesta"], "abnt_hints": ["NBR 15845"]},
    {"material_id": "grass_landscape", "label": "Grama", "base": "#4f8f46", "accent": "#376b31", "finish": "matte", "disciplines": ["flora", "topos"], "abnt_hints": ["paisagismo"]},
    {"material_id": "earth_soil_compact", "label": "Terra Compactada", "base": "#8b6a49", "accent": "#5f452d", "finish": "rough", "disciplines": ["topos", "flora"], "abnt_hints": ["drenagem"]},
    {"material_id": "water_surface_pool", "label": "Agua", "base": "#4aa5d2", "accent": "#1f6e91", "finish": "gloss", "disciplines": ["naiade", "topos"], "abnt_hints": ["impermeabilizacao"]},
    {"material_id": "paver_interlocking", "label": "Piso Intertravado", "base": "#b38f73", "accent": "#8d6b51", "finish": "rough", "disciplines": ["topos", "vesta"], "abnt_hints": ["acessibilidade"]},
    {"material_id": "asphalt_urban_dark", "label": "Asfalto", "base": "#4a4f55", "accent": "#2c3137", "finish": "matte", "disciplines": ["topos"], "abnt_hints": ["mobilidade"]},
    {"material_id": "metal_roof_panel", "label": "Cobertura Metalica", "base": "#84929d", "accent": "#5d6a74", "finish": "semi_gloss", "disciplines": ["vesta"], "abnt_hints": ["NBR 14513"]},
    {"material_id": "ceramic_roof_tile", "label": "Telha Ceramica", "base": "#b86a43", "accent": "#8f4c30", "finish": "rough", "disciplines": ["vesta"], "abnt_hints": ["NBR 15310"]},
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _relative_to_root(path: Path) -> str:
    return str(path.resolve().relative_to(ROOT)).replace("\\", "/")


def _pattern_image(material: Dict[str, Any], size: int, mode: str) -> Image.Image:
    seed = random.Random(f"{material['material_id']}::{mode}")
    base = Image.new("RGB", (size, size), material["base"])
    draw = ImageDraw.Draw(base)
    accent = material["accent"]
    for _ in range(90):
        x1 = seed.randint(0, size - 8)
        y1 = seed.randint(0, size - 8)
        width = seed.randint(6, 32)
        height = seed.randint(6, 32)
        draw.rectangle((x1, y1, x1 + width, y1 + height), fill=accent if seed.random() > 0.5 else material["base"])

    if mode == "albedo":
        return base
    if mode == "roughness":
        value = 210 if material["finish"] in {"gloss", "polished"} else 136
        return Image.new("L", (size, size), color=value)
    if mode == "ao":
        image = Image.new("L", (size, size), color=180)
        draw_gray = ImageDraw.Draw(image)
        draw_gray.ellipse((24, 24, size - 24, size - 24), fill=220)
        return image
    if mode == "normal":
        image = Image.new("RGB", (size, size), color=(128, 128, 255))
        draw_normal = ImageDraw.Draw(image)
        for _ in range(40):
            x1 = seed.randint(0, size - 12)
            y1 = seed.randint(0, size - 12)
            draw_normal.rectangle((x1, y1, x1 + 10, y1 + 10), fill=(140, 120, 255))
        return image
    raise ValueError(f"Unsupported texture mode: {mode}")


def _preview_image(material: Dict[str, Any]) -> Image.Image:
    image = Image.new("RGB", (360, 220), color="#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((12, 12, 348, 208), radius=18, fill="#ffffff", outline="#cbd5e1", width=2)
    draw.rectangle((28, 28, 150, 150), fill=material["base"], outline=material["accent"], width=3)
    draw.text((168, 38), material["label"], fill="#0f172a")
    draw.text((168, 70), material["material_id"], fill="#334155")
    draw.text((168, 102), f"finish: {material['finish']}", fill="#475569")
    draw.text((168, 134), ", ".join(material["disciplines"]), fill="#475569")
    draw.text((28, 172), ", ".join(material["abnt_hints"]), fill="#64748b")
    return image


def generate_texture_sets() -> Dict[str, Any]:
    generated_materials: List[Dict[str, Any]] = []

    for material in MATERIALS:
        material_root = TEXTURE_ROOT / material["material_id"]
        material_root.mkdir(parents=True, exist_ok=True)
        albedo_path = material_root / "albedo.png"
        normal_path = material_root / "normal.png"
        roughness_path = material_root / "roughness.png"
        ao_path = material_root / "ao.png"
        preview_path = material_root / "preview.png"

        _pattern_image(material, 512, "albedo").save(albedo_path, format="PNG")
        _pattern_image(material, 512, "normal").save(normal_path, format="PNG")
        _pattern_image(material, 512, "roughness").save(roughness_path, format="PNG")
        _pattern_image(material, 512, "ao").save(ao_path, format="PNG")
        _preview_image(material).save(preview_path, format="PNG")

        profile_path = MATERIAL_PROFILE_ROOT / f"{material['material_id']}.json"
        profile_path.parent.mkdir(parents=True, exist_ok=True)
        profile_payload = {
            "material_id": material["material_id"],
            "label": material["label"],
            "finish": material["finish"],
            "base_color": material["base"],
            "accent_color": material["accent"],
            "discipline_applicability": material["disciplines"],
            "abnt_hints": material["abnt_hints"],
            "texture_set": {
                "albedo": _relative_to_root(albedo_path),
                "normal": _relative_to_root(normal_path),
                "roughness": _relative_to_root(roughness_path),
                "ao": _relative_to_root(ao_path),
                "preview": _relative_to_root(preview_path),
            },
            "generated_at": _now_iso(),
        }
        profile_path.write_text(json.dumps(profile_payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        generated_materials.append(profile_payload)

    report = {
        "generated_at": _now_iso(),
        "texture_material_count": len(generated_materials),
        "texture_map_count": len(generated_materials) * 5,
        "materials": [
            {
                "material_id": item["material_id"],
                "label": item["label"],
                "disciplines": item["discipline_applicability"],
                "preview": item["texture_set"]["preview"],
            }
            for item in generated_materials
        ],
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return report


def main() -> int:
    report = generate_texture_sets()
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
