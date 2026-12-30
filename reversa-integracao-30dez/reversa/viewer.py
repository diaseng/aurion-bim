"""APS-1/2/3 — link de visualização só-leitura com expiração, webhook e
configurador paramétrico simples. Conceito genérico: compartilhar modelo
por link assinado que expira, sem instalar nada."""
import hashlib, hmac, json, time


def make_viewer_link(base_url, project_id, secret, ttl_seconds=3600, now=None,
                     scope="read"):
    if scope != "read":
        raise ValueError("link de viewer é só leitura")
    now = int(time.time() if now is None else now)
    exp = now + int(ttl_seconds)
    payload = f"{project_id}|{scope}|{exp}"
    sig = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return {"url": f"{base_url.rstrip('/')}/v/{project_id}?exp={exp}&sig={sig}",
            "project_id": project_id, "scope": scope, "expires_at": exp}


def verify_viewer_link(project_id, exp, sig, secret, now=None):
    now = int(time.time() if now is None else now)
    if now > int(exp):
        return {"ok": False, "reason": "expirado"}
    payload = f"{project_id}|read|{int(exp)}"
    expected = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    ok = hmac.compare_digest(expected, sig)
    return {"ok": ok, "reason": "ok" if ok else "assinatura inválida"}


def viewer_manifest(project_id, elements):
    """Manifesto leve p/ viewer web: id, tipo, caixa envolvente, propriedades."""
    out = []
    for e in elements:
        out.append({"id": e["id"], "type": e.get("type", "generico"),
                    "bbox": list(e["bbox"]), "props": dict(e.get("props", {}))})
    return {"project_id": project_id, "format": "aurion-viewer-manifest/1",
            "count": len(out), "elements": out}


def webhook_event(event_type, project_id, data, secret):
    body = json.dumps({"type": event_type, "project_id": project_id,
                       "data": data}, sort_keys=True)
    sig = hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()
    return {"body": body, "signature": sig,
            "headers": {"Content-Type": "application/json",
                        "X-Aurion-Signature": sig}}


def configurate(base_params, choices, allowed):
    """Configurador (chalé/HB): valida escolhas contra opções permitidas."""
    params = dict(base_params)
    for k, v in choices.items():
        if k not in allowed:
            raise ValueError(f"parâmetro não configurável: {k}")
        if v not in allowed[k]:
            raise ValueError(f"valor não permitido para {k}: {v!r}")
        params[k] = v
    return params


class LinkRegistry:
    """Revogação de links de viewer (APS-1 aprofundado): link válido só se
    assinatura ok, não expirado e não revogado."""
    def __init__(self):
        self.revoked = set()
    def revoke(self, project_id, exp):
        self.revoked.add((project_id, int(exp)))
    def verify(self, project_id, exp, sig, secret, now=None):
        if (project_id, int(exp)) in self.revoked:
            return {"ok": False, "reason": "revogado"}
        return verify_viewer_link(project_id, exp, sig, secret, now=now)

def manifest_subset(manifest, types=None, discipline=None):
    """Filtra manifesto p/ compartilhar só parte do modelo (só-leitura)."""
    els = [e for e in manifest["elements"]
           if (types is None or e["type"] in types)
           and (discipline is None or e["props"].get("discipline") == discipline)]
    return {**manifest, "count": len(els), "elements": els}
