import os
import time
import json
from pathlib import Path

# ============================================================
# 1) HARD DISABLE PROXY in this process (Gradio uses httpx)
#    This prevents Gradio localhost self-check from going through proxy.
# ============================================================
for k in (
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
    "http_proxy", "https_proxy", "all_proxy",
    "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE",
):
    if k in os.environ:
        os.environ.pop(k, None)

# Ensure localhost bypass
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
os.environ["no_proxy"] = "127.0.0.1,localhost"

# Optional: disable Gradio telemetry (if your environment blocks outbound)
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")


import requests
import gradio as gr

# ============================================================
# 2) Monkeypatch Gradio API schema generation (fix bool schema crash)
#    More robust: patch BOTH routes.api_info and Blocks.get_api_info.
# ============================================================
def _safe_api_payload():
    return {
        "named_endpoints": {},
        "unnamed_endpoints": {},
        "documentation": "",
    }

# Patch routes.api_info
try:
    import gradio.routes as gr_routes

    def _safe_api_info(*args, **kwargs):
        return _safe_api_payload()

    gr_routes.api_info = _safe_api_info
except Exception:
    pass

# Patch Blocks.get_api_info (some versions call this directly)
try:
    import gradio.blocks as gr_blocks

    def _safe_get_api_info(self, *args, **kwargs):
        return _safe_api_payload()

    gr_blocks.Blocks.get_api_info = _safe_get_api_info
except Exception:
    pass


# =========================
# Config
# =========================
ROOT = Path(__file__).resolve().parents[2]

ORCH = os.getenv("AURION_ORCH_URL", "http://127.0.0.1:7005").rstrip("/")
PORT = int(os.getenv("AURION_FRONTEND_PORT", "7860"))

THEME_CSS = ROOT / "apps" / "frontend" / "assets" / "theme.css"
LOGO = ROOT / "apps" / "frontend" / "assets" / "aurion_logo.png"


# =========================
# Requests session (also ignore env proxies)
# =========================
SESSION = requests.Session()
SESSION.trust_env = False


def _safe_json(resp: requests.Response):
    try:
        return resp.json()
    except Exception:
        return {"_raw": resp.text, "_status": resp.status_code}


def api_get(path: str):
    url = ORCH + path
    r = SESSION.get(url, timeout=30)
    r.raise_for_status()
    return _safe_json(r)


def api_post(path: str, payload: dict):
    url = ORCH + path
    r = SESSION.post(url, json=payload, timeout=60)
    r.raise_for_status()
    return _safe_json(r)


def api_put(path: str, payload: dict):
    url = ORCH + path
    r = SESSION.put(url, json=payload, timeout=60)
    r.raise_for_status()
    return _safe_json(r)


def api_delete(path: str):
    url = ORCH + path
    r = SESSION.delete(url, timeout=30)
    r.raise_for_status()
    return _safe_json(r)


# =========================
# Vesta proxy routes (no orquestrador)
# =========================
def list_families():
    data = api_get("/vesta/families")
    if isinstance(data, list):
        items = data
    else:
        items = data.get("items") or data.get("families") or []
    out = []
    for it in items:
        if isinstance(it, str):
            out.append(it)
        elif isinstance(it, dict):
            out.append(it.get("id") or it.get("name") or it.get("family_id") or "unknown")
    out = sorted(set([x for x in out if x and x != "unknown"]))
    return out


def get_family(family_id: str):
    return api_get(f"/vesta/families/{family_id}")


def create_family(payload: dict):
    return api_post("/vesta/families", payload)


def update_family(family_id: str, payload: dict):
    return api_put(f"/vesta/families/{family_id}", payload)


def delete_family(family_id: str):
    return api_delete(f"/vesta/families/{family_id}")


def submit_job(payload: dict):
    return api_post("/vesta/jobs/submit", payload)


def get_job(job_id: str):
    return api_get(f"/vesta/jobs/{job_id}")


# =========================
# UI helpers
# =========================
DEFAULT_SPEC = {
    "id": "",
    "family_type": "Door",
    "name": "",
    "params": {
        "width_m": 0.9,
        "height_m": 2.1,
        "thickness_m": 0.04,
        "frame_m": 0.06,
        "sill_m": 0.02,
        "material": "Generic",
        "sinapi_code": "",
    },
}

FAMILY_TYPES = ["Door", "Window", "Wall", "Generic"]


def spec_from_ui(family_id, family_type, name, width_m, height_m, thickness_m, frame_m, sill_m, material, sinapi_code):
    return {
        "id": family_id or "",
        "family_type": family_type,
        "name": name or family_id or "",
        "params": {
            "width_m": float(width_m),
            "height_m": float(height_m),
            "thickness_m": float(thickness_m),
            "frame_m": float(frame_m),
            "sill_m": float(sill_m),
            "material": material or "Generic",
            "sinapi_code": (sinapi_code or "").strip(),
        },
    }


def ui_from_spec(spec: dict):
    spec = spec or {}
    params = spec.get("params") or {}
    return (
        spec.get("id") or "",
        spec.get("family_type") or "Door",
        spec.get("name") or "",
        float(params.get("width_m") or 0.9),
        float(params.get("height_m") or 2.1),
        float(params.get("thickness_m") or 0.04),
        float(params.get("frame_m") or 0.06),
        float(params.get("sill_m") or 0.02),
        params.get("material") or "Generic",
        params.get("sinapi_code") or "",
    )


def fmt_status(ok: bool, title: str, details):
    payload = details if isinstance(details, dict) else {"message": str(details)}
    return json.dumps({"ok": ok, "title": title, "details": payload}, ensure_ascii=False, indent=2)


def filter_list(items, q):
    q = (q or "").strip().lower()
    if not q:
        return items
    return [x for x in items if q in x.lower()]


def resolve_path_maybe(p: str | None) -> str | None:
    if not p:
        return None
    try:
        p = os.path.expandvars(p)
        pp = Path(p)
        if pp.exists():
            return str(pp)
        cand = (ROOT / p).resolve()
        if cand.exists():
            return str(cand)
        cand2 = (Path.cwd() / p).resolve()
        if cand2.exists():
            return str(cand2)
        return p
    except Exception:
        return p


def poll_job_until_done(job_id: str, timeout_s: int = 120, poll_s: float = 1.0):
    t0 = time.time()
    while True:
        st = get_job(job_id)
        status = (st.get("status") or st.get("state") or "").lower()

        if status in ("done", "completed", "success", "succeeded"):
            return st
        if status in ("error", "failed", "failure"):
            return st

        if time.time() - t0 > timeout_s:
            st["_timeout"] = True
            return st

        time.sleep(poll_s)


# =========================
# Build Gradio
# =========================
css = ""
if THEME_CSS.exists():
    css = THEME_CSS.read_text(encoding="utf-8", errors="ignore")


def make_model3d():
    try:
        return gr.Model3D(label="Preview", value=None, interactive=False, height=520)
    except TypeError:
        return gr.Model3D(label="Preview", value=None, interactive=False)


with gr.Blocks(css=css, title="Aurion BIM • Vesta") as demo:
    with gr.Row():
        if LOGO.exists():
            gr.Image(str(LOGO), show_label=False, container=False, height=48)
        gr.Markdown("## **Aurion BIM — Vesta (Revit-like)**  \nCatálogo • Propriedades • Preview 3D • Jobs")

    spec_state = gr.State(DEFAULT_SPEC)

    with gr.Row(equal_height=True):
        with gr.Column(scale=1, min_width=280):
            gr.Markdown("### Catálogo de Famílias")
            search = gr.Textbox(label="Buscar", placeholder="porta, janela, parede...", value="")
            refresh_btn = gr.Button("🔄 Atualizar", variant="secondary")
            family_list = gr.Dropdown(label="Famílias", choices=[], value=None, interactive=True)

            gr.Markdown("### CRUD")
            family_id = gr.Textbox(label="ID (slug)", placeholder="Door_SingleFlush", value="")
            family_type = gr.Dropdown(label="Tipo", choices=FAMILY_TYPES, value="Door")
            family_name = gr.Textbox(label="Nome", placeholder="Porta lisa simples", value="")

            with gr.Row():
                new_btn = gr.Button("➕ Novo", variant="secondary")
                save_btn = gr.Button("💾 Salvar", variant="primary")
            del_btn = gr.Button("🗑️ Excluir", variant="stop")

        with gr.Column(scale=1, min_width=320):
            gr.Markdown("### Propriedades")
            width_m = gr.Number(label="Largura (m)", value=0.9, precision=3)
            height_m = gr.Number(label="Altura (m)", value=2.1, precision=3)
            thickness_m = gr.Number(label="Espessura (m)", value=0.04, precision=3)
            frame_m = gr.Number(label="Moldura (m)", value=0.06, precision=3)
            sill_m = gr.Number(label="Peitoril (m)", value=0.02, precision=3)
            material = gr.Dropdown(
                label="Material",
                choices=["Generic", "Wood", "Metal", "Concrete", "Glass"],
                value="Generic",
            )
            sinapi_code = gr.Textbox(label="Código SINAPI", placeholder="Ex: 12345", value="")

            gr.Markdown("### Job / Geração")
            timeout_s = gr.Slider(label="Timeout (s)", minimum=10, maximum=300, value=120, step=5)
            generate_btn = gr.Button("⚙️ Gerar", variant="primary")

        with gr.Column(scale=2, min_width=520):
            gr.Markdown("### Preview 3D (GLB)")
            model = make_model3d()
            gr.Markdown("### Status / Logs")
            status = gr.Code(
                label="status.json",
                language="json",
                value=fmt_status(True, "Pronto", {"orch": ORCH, "NO_PROXY": os.environ.get("NO_PROXY", "")}),
            )

    def do_refresh(q):
        try:
            items = filter_list(list_families(), q)
            return (
                gr.Dropdown(choices=items, value=(items[0] if items else None)),
                fmt_status(True, "Catálogo atualizado", {"count": len(items)}),
            )
        except Exception as e:
            return (
                gr.Dropdown(choices=[], value=None),
                fmt_status(False, "Falha ao listar famílias", {"error": str(e), "orch": ORCH}),
            )

    refresh_btn.click(do_refresh, inputs=[search], outputs=[family_list, status])
    search.change(do_refresh, inputs=[search], outputs=[family_list, status])

    def do_select(fid):
        if not fid:
            return ("", "Door", "", 0.9, 2.1, 0.04, 0.06, 0.02, "Generic", "", DEFAULT_SPEC, None, fmt_status(True, "Nada selecionado", {}))
        try:
            spec = get_family(fid)
            vals = ui_from_spec(spec)
            return (*vals, spec, None, fmt_status(True, "Família carregada", {"id": fid}))
        except Exception as e:
            return ("", "Door", "", 0.9, 2.1, 0.04, 0.06, 0.02, "Generic", "", DEFAULT_SPEC, None, fmt_status(False, "Falha ao carregar", {"id": fid, "error": str(e)}))

    family_list.change(
        do_select,
        inputs=[family_list],
        outputs=[family_id, family_type, family_name, width_m, height_m, thickness_m, frame_m, sill_m, material, sinapi_code, spec_state, model, status],
    )

    def do_new():
        spec = DEFAULT_SPEC.copy()
        return ("", "Door", "", 0.9, 2.1, 0.04, 0.06, 0.02, "Generic", "", spec, None, fmt_status(True, "Novo spec", {"hint": "Preencha e clique Salvar"}))

    new_btn.click(do_new, outputs=[family_id, family_type, family_name, width_m, height_m, thickness_m, frame_m, sill_m, material, sinapi_code, spec_state, model, status])

    def do_save(fid, ftype, name, w, h, t, fr, si, mat, sinapi):
        spec = spec_from_ui(fid, ftype, name, w, h, t, fr, si, mat, sinapi)
        if not spec["id"]:
            return DEFAULT_SPEC, fmt_status(False, "ID obrigatório", {"hint": "Use algo como Door_SingleFlush"})
        try:
            try:
                out = update_family(spec["id"], spec)
                return spec, fmt_status(True, "Atualizado", out)
            except Exception:
                out = create_family(spec)
                return spec, fmt_status(True, "Criado", out)
        except Exception as e:
            return spec, fmt_status(False, "Falha ao salvar", {"id": spec["id"], "error": str(e)})

    save_btn.click(
        do_save,
        inputs=[family_id, family_type, family_name, width_m, height_m, thickness_m, frame_m, sill_m, material, sinapi_code],
        outputs=[spec_state, status],
    )

    def do_delete(fid):
        if not fid:
            return fmt_status(False, "Selecione um ID", {})
        try:
            out = delete_family(fid)
            return fmt_status(True, "Excluído", out)
        except Exception as e:
            return fmt_status(False, "Falha ao excluir", {"id": fid, "error": str(e)})

    del_btn.click(do_delete, inputs=[family_id], outputs=[status])

    def do_generate(fid, ftype, name, w, h, t, fr, si, mat, sinapi, timeout_s):
        spec = spec_from_ui(fid, ftype, name, w, h, t, fr, si, mat, sinapi)
        if not spec["id"]:
            return None, fmt_status(False, "ID obrigatório", {"hint": "Salve o spec antes de gerar"})

        try:
            payload = {"family_id": spec["id"], "spec": spec}
            job = submit_job(payload)
            job_id = job.get("job_id") or job.get("id") or job.get("jid")
            if not job_id:
                return None, fmt_status(False, "Job sem ID", job)

            st = poll_job_until_done(job_id, timeout_s=int(timeout_s), poll_s=1.0)

            status_lower = (st.get("status") or st.get("state") or "").lower()
            manifest = st.get("manifest") or {}
            glb = manifest.get("glb_path") or manifest.get("preview_glb") or manifest.get("artifact_glb")
            glb = resolve_path_maybe(glb)

            if status_lower in ("error", "failed", "failure"):
                return None, fmt_status(False, "Job falhou", {"job_id": job_id, **st})

            if st.get("_timeout"):
                return None, fmt_status(False, "Timeout aguardando job", {"job_id": job_id, **st})

            if glb and Path(glb).exists():
                return glb, fmt_status(True, "Job concluído", {"job_id": job_id, **st})

            return None, fmt_status(True, "Job concluído (sem GLB detectável)", {"job_id": job_id, **st})

        except Exception as e:
            return None, fmt_status(False, "Falha ao gerar", {"error": str(e), "orch": ORCH})

    generate_btn.click(
        do_generate,
        inputs=[family_id, family_type, family_name, width_m, height_m, thickness_m, frame_m, sill_m, material, sinapi_code, timeout_s],
        outputs=[model, status],
    )

    demo.load(do_refresh, inputs=[search], outputs=[family_list, status])


# =========================
# Launch
# =========================
demo.queue().launch(
    server_name="127.0.0.1",
    server_port=PORT,
    inbrowser=True,
    show_api=False,
    share=False,
    max_threads=16,
    # Important for loading local .glb files into Model3D:
    allowed_paths=[str(ROOT)],
)