"""CT-1/PLM-1/SW-5 — configuração, BOM, efetividade por variante/serial,
onde-usado e ordem de mudança (ECO). Conceito genérico de gestão de
configuração; dossiê sai por configuração, sem veredito automático."""


class ConfigManager:
    def __init__(self):
        self.parts = {}       # part_id -> {name, revision, mass_kg}
        self.bom = {}         # parent -> [(child, qty, variants|None)]
        self.ecos = []

    def add_part(self, part_id, name, revision="A", mass_kg=0.0):
        self.parts[part_id] = {"name": name, "revision": revision, "mass_kg": mass_kg}
        return self.parts[part_id]

    def add_bom_line(self, parent, child, qty, variants=None, serial_from=None, serial_to=None):
        for p in (parent, child):
            if p not in self.parts:
                raise ValueError(f"peça desconhecida: {p}")
        self.bom.setdefault(parent, []).append(
            {"child": child, "qty": qty, "variants": variants,
             "serial_from": serial_from, "serial_to": serial_to})

    def explode(self, parent, variant=None, factor=1, serial=None):
        """BOM achatada p/ uma variante (efetividade)."""
        out = {}
        for line in self.bom.get(parent, []):
            if line["variants"] is not None and variant not in line["variants"]:
                continue
            if serial is not None:
                if line.get("serial_from") is not None and serial < line["serial_from"]:
                    continue
                if line.get("serial_to") is not None and serial > line["serial_to"]:
                    continue
            qty = factor * line["qty"]
            out[line["child"]] = out.get(line["child"], 0) + qty
            for k, v in self.explode(line["child"], variant, qty, serial).items():
                out[k] = out.get(k, 0) + v
        return out

    def where_used(self, part_id):
        return [parent for parent, lines in self.bom.items()
                if any(l["child"] == part_id for l in lines)]

    def total_mass(self, parent, variant=None):
        flat = self.explode(parent, variant)
        return round(sum(self.parts[p]["mass_kg"] * q for p, q in flat.items()), 4)

    def eco(self, eco_id, part_id, new_revision, reason, approved_by):
        if not approved_by:
            raise ValueError("ECO exige aprovador nomeado")
        old = self.parts[part_id]["revision"]
        self.parts[part_id]["revision"] = new_revision
        record = {"eco_id": eco_id, "part": part_id, "from": old,
                  "to": new_revision, "reason": reason, "approved_by": approved_by}
        self.ecos.append(record)
        return record

    def dossier(self, parent, variant=None):
        flat = self.explode(parent, variant)
        return {"assembly": parent, "variant": variant,
                "parts": [{"id": p, "qty": q, **self.parts[p]}
                          for p, q in sorted(flat.items())],
                "total_mass_kg": self.total_mass(parent, variant),
                "note": "dossiê por configuração; conformidade é da autoridade/RT"}

    def where_used_recursive(self, part_id):
        """Todos os ancestrais (onde-usado transitivo)."""
        seen, stack = set(), list(self.where_used(part_id))
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(self.where_used(cur))
        return sorted(seen)
