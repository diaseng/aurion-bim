#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Aurion BIM — Pipeline/Worker CLI (robusto)
=========================================
Este script é o “canivete suíço” do pipeline do Aurion BIM para:
- Descobrir/registrar engines (Vesta/Topos/Saturno/Flora/etc) no Orquestrador (via /health /capabilities)
- Submeter jobs e fazer polling
- Converter/otimizar artefatos 3D (IFC->GLB, OBJ, STL, etc) usando:
    - IfcOpenShell/IfcConvert (LGPL-3)
    - Blender headless + Bonsai/BlenderBIM (GPL-3) para autoramento/manipulação IFC e export glTF/GLB
- Aplicar técnicas de otimização 3D:
    - Proxies (versões lowpoly substitutas)
    - Decimation/Retopologia (Decimate modifier)
    - LOD (múltiplos níveis)
    - Baking (normal/AO) *opcional*
    - Otimização de texturas (downscale/compress) *opcional*

Uso típico (Windows PowerShell/CMD):
------------------------------------
1) Ativar ambiente:
   call aurion_env_activate.cmd
   set "AURION_ORCH_URL=http://127.0.0.1:7005"

2) Checar orquestrador:
   python aurion_pipeline.py orch ping

3) Registrar engines (ex.: vesta/topos/saturno/flora):
   python aurion_pipeline.py orch discover --engines vesta=http://127.0.0.1:7010 topos=http://127.0.0.1:7011

4) Submeter um job (genérico):
   python aurion_pipeline.py jobs submit --module vesta --endpoint /vesta/jobs/submit --payload payload.json

5) Converter IFC->GLB com IfcConvert (rápido/CI):
   python aurion_pipeline.py convert ifc2glb --input projeto.ifc --output projeto.glb --engine ifcconvert

6) Converter IFC->GLB com Blender headless + Bonsai (mais “BIM-aware”):
   python aurion_pipeline.py convert ifc2glb --input projeto.ifc --output projeto.glb --engine blender \
       --blender "C:\\Program Files\\Blender Foundation\\Blender 4.2\\blender.exe" \
       --blender-addons "C:\\Users\\<you>\\AppData\\Roaming\\Blender Foundation\\Blender\\4.2\\scripts\\addons" \
       --enable-bonsai

7) Otimizar um GLB (decimate, gerar LODs, proxies):
   python aurion_pipeline.py optimize glb --input modelo.glb --outdir out_opt --blender "C:\\...\\blender.exe" \
       --decimate 0.35 --lod-levels 3 --proxy

Observação importante:
----------------------
- Se você usar Blender+Bonsai/BlenderBIM, isso é GPL-3; mantenha esse passo em worker separado se quiser isolar licença.
- IfcOpenShell/IfcConvert é LGPL-3 e costuma ser “o default” para conversão em CI.

Requisitos opcionais:
---------------------
- requests (HTTP)
- pyyaml (se você quiser config YAML)
- pillow (para downscale/compress de texturas)
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import logging
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, List

try:
    import requests  # type: ignore
except Exception:
    requests = None  # type: ignore


# =============================================================================
# Logging
# =============================================================================
LOG = logging.getLogger("aurion_pipeline")


def setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


# =============================================================================
# Environment hardening: proxy off (local-first)
# =============================================================================
PROXY_ENV_KEYS = (
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
    "http_proxy", "https_proxy", "all_proxy",
    "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE",
)


def hard_disable_proxy_env() -> None:
    for k in PROXY_ENV_KEYS:
        if k in os.environ:
            os.environ.pop(k, None)
    os.environ["NO_PROXY"] = "127.0.0.1,localhost"
    os.environ["no_proxy"] = "127.0.0.1,localhost"
    # opcional: telemetria do Gradio/ambientes bloqueados
    os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")


# =============================================================================
# Small utils
# =============================================================================
def read_json_file(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json_file(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def which_or_fail(name: str) -> str:
    p = shutil.which(name)
    if not p:
        raise SystemExit(f"Não encontrei '{name}' no PATH. Instale ou forneça caminho explícito.")
    return p


def run_cmd(cmd: List[str], cwd: Optional[Path] = None, env: Optional[dict] = None, check: bool = True) -> subprocess.CompletedProcess:
    LOG.debug("CMD: %s", " ".join(cmd))
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=env,
        check=check,
        capture_output=True,
        text=True,
    )


def http_session() -> "requests.Session":
    if requests is None:
        raise SystemExit("Dependência ausente: requests. Instale com: pip install requests")
    s = requests.Session()
    s.trust_env = False  # ignora proxy do sistema
    return s


# =============================================================================
# Orchestrator client
# =============================================================================
@dataclasses.dataclass
class OrchClient:
    base_url: str
    timeout_s: int = 30

    def _url(self, path: str) -> str:
        return self.base_url.rstrip("/") + path

    def get(self, path: str) -> Any:
        s = http_session()
        r = s.get(self._url(path), timeout=self.timeout_s)
        r.raise_for_status()
        try:
            return r.json()
        except Exception:
            return {"_raw": r.text, "_status": r.status_code}

    def post(self, path: str, payload: dict) -> Any:
        s = http_session()
        r = s.post(self._url(path), json=payload, timeout=self.timeout_s)
        r.raise_for_status()
        try:
            return r.json()
        except Exception:
            return {"_raw": r.text, "_status": r.status_code}

    def put(self, path: str, payload: dict) -> Any:
        s = http_session()
        r = s.put(self._url(path), json=payload, timeout=self.timeout_s)
        r.raise_for_status()
        try:
            return r.json()
        except Exception:
            return {"_raw": r.text, "_status": r.status_code}


def orch_from_env() -> OrchClient:
    base = os.getenv("AURION_ORCH_URL", "http://127.0.0.1:7005").rstrip("/")
    return OrchClient(base_url=base)


# =============================================================================
# Engine discovery/registration (contrato simples)
# =============================================================================
def fetch_engine_capabilities(engine_url: str) -> Dict[str, Any]:
    """Tenta ler /health e /capabilities de uma engine."""
    if requests is None:
        raise SystemExit("requests ausente.")
    s = http_session()
    out: Dict[str, Any] = {"url": engine_url.rstrip("/")}
    for path in ("/health", "/capabilities"):
        try:
            r = s.get(engine_url.rstrip("/") + path, timeout=10)
            out[path] = r.json() if "application/json" in (r.headers.get("content-type") or "") else r.text
            out[path + "_status"] = r.status_code
        except Exception as e:
            out[path] = {"error": str(e)}
            out[path + "_status"] = -1
    return out


def orch_discover_and_register(
    orch: OrchClient,
    engines: Dict[str, str],
    register_endpoint: str = "/registry/engines/register",
) -> Dict[str, Any]:
    """
    Descobre capabilities e registra no orquestrador.
    Se o endpoint não existir ainda, você pode apenas imprimir e usar depois.
    """
    results: Dict[str, Any] = {"registered": {}, "discovered": {}}
    for name, url in engines.items():
        cap = fetch_engine_capabilities(url)
        results["discovered"][name] = cap

        payload = {
            "name": name,
            "url": url.rstrip("/"),
            "health": cap.get("/health"),
            "capabilities": cap.get("/capabilities"),
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        try:
            reg = orch.post(register_endpoint, payload)
            results["registered"][name] = {"ok": True, "response": reg}
        except Exception as e:
            # se o registro ainda não existir, não quebrar o pipeline
            results["registered"][name] = {"ok": False, "error": str(e), "hint": f"Crie {register_endpoint} no orquestrador"}
    return results


# =============================================================================
# Jobs helper (submit/poll)
# =============================================================================
def submit_job(orch: OrchClient, endpoint: str, payload: dict) -> Dict[str, Any]:
    return orch.post(endpoint, payload)


def poll_job(orch: OrchClient, endpoint_get: str, job_id: str, timeout_s: int = 120, poll_s: float = 1.0) -> Dict[str, Any]:
    t0 = time.time()
    while True:
        st = orch.get(endpoint_get.format(job_id=job_id))
        status = (st.get("status") or st.get("state") or "").lower()
        if status in ("done", "completed", "success", "succeeded"):
            return st
        if status in ("error", "failed", "failure"):
            return st
        if time.time() - t0 > timeout_s:
            st["_timeout"] = True
            return st
        time.sleep(poll_s)


# =============================================================================
# Conversion tools
# =============================================================================
def ifcconvert_available() -> Optional[str]:
    # IfcConvert pode vir como binário no PATH (IfcOpenShell)
    return shutil.which("IfcConvert") or shutil.which("ifcconvert")


def convert_ifc_to_glb_ifcconvert(input_ifc: Path, output_glb: Path, extra: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Conversão rápida para CI usando IfcConvert.
    Nota: opções variam por build; mantemos conservador.
    """
    bin_path = ifcconvert_available() or which_or_fail("IfcConvert")
    output_glb.parent.mkdir(parents=True, exist_ok=True)
    cmd = [bin_path, str(input_ifc), str(output_glb)]
    if extra:
        cmd.extend(extra)
    cp = run_cmd(cmd, check=False)
    ok = (cp.returncode == 0) and output_glb.exists()
    return {
        "ok": ok,
        "engine": "ifcconvert",
        "input": str(input_ifc),
        "output": str(output_glb),
        "returncode": cp.returncode,
        "stdout": cp.stdout[-4000:],
        "stderr": cp.stderr[-4000:],
    }


BLENDER_EXPORT_SCRIPT_TEMPLATE = r'''
# Blender background script generated by aurion_pipeline.py
import os
import sys
import json
from pathlib import Path

# Args passed after "--"
argv = sys.argv
argv = argv[argv.index("--") + 1:] if "--" in argv else []

def arg(name, default=None):
    if name in argv:
        i = argv.index(name)
        if i + 1 < len(argv):
            return argv[i+1]
    return default

in_path  = arg("--input")
out_path = arg("--output")
do_dec   = float(arg("--decimate", "0"))
lod_lvls = int(arg("--lod_levels", "0"))
make_proxy = arg("--proxy", "0") == "1"
tex_max = int(arg("--tex_max", "0"))

if not in_path or not out_path:
    raise SystemExit("Missing --input / --output")

# --- Scene cleanup
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)

# --- Optional: enable Bonsai/BlenderBIM addon (name can vary)
enable_bonsai = arg("--enable_bonsai", "0") == "1"
if enable_bonsai:
    # Try common addon module names
    candidates = ["bonsai", "blenderbim", "ifcopenshell"]  # vary by install
    for m in candidates:
        try:
            bpy.ops.preferences.addon_enable(module=m)
        except Exception:
            pass

# --- Import IFC or GLB/OBJ
ext = Path(in_path).suffix.lower()

def import_any(path):
    if ext == ".ifc":
        # BlenderBIM/Bonsai IFC import operators vary
        # Try Bonsai/BlenderBIM operator first; fall back to ifcOpenShell-based ones if present.
        ok = False
        for op in [
            ("bim.load_project", {"filepath": path}),
            ("import_scene.ifc", {"filepath": path}),
        ]:
            try:
                getattr(bpy.ops, op[0].split(".")[0]).__getattribute__(op[0].split(".")[1])(**op[1])
                ok = True
                break
            except Exception:
                pass
        if not ok:
            raise RuntimeError("Falha ao importar IFC. Verifique se Bonsai/BlenderBIM está instalado e habilitado.")
    elif ext in [".glb", ".gltf"]:
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        bpy.ops.import_scene.obj(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        raise RuntimeError(f"Formato não suportado: {ext}")

import_any(in_path)

# Ensure something selected
objs = [o for o in bpy.context.scene.objects if o.type in {"MESH", "CURVE", "SURFACE"}]
for o in objs:
    o.select_set(True)

# Convert curves to meshes if needed
for o in list(objs):
    if o.type != "MESH":
        bpy.context.view_layer.objects.active = o
        try:
            bpy.ops.object.convert(target='MESH')
        except Exception:
            pass

objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]

# --- Optimization: Decimate
def apply_decimate(obj, ratio):
    if ratio <= 0 or ratio >= 1:
        return
    mod = obj.modifiers.new(name="AurionDecimate", type="DECIMATE")
    mod.ratio = ratio
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    try:
        bpy.ops.object.modifier_apply(modifier=mod.name)
    except Exception:
        pass

if do_dec > 0:
    for o in objs:
        apply_decimate(o, do_dec)

# --- Proxy creation: duplicate lowpoly objects with suffix _proxy
#     (simple strategy: duplicate and decimate more)
if make_proxy:
    for o in objs:
        dup = o.copy()
        dup.data = o.data.copy()
        dup.name = o.name + "_proxy"
        bpy.context.collection.objects.link(dup)
        apply_decimate(dup, min(0.15, do_dec if do_dec > 0 else 0.15))

# --- LOD: create multiple versions (lod0..lodN) by duplicating+decimating
#     (very simple LOD pipeline; production pode usar heurística por área/volume)
if lod_lvls and lod_lvls > 1:
    base = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.endswith("_proxy")]
    for li in range(1, lod_lvls):
        ratio = max(0.05, 1.0 - (li * (0.25)))
        for o in base:
            dup = o.copy()
            dup.data = o.data.copy()
            dup.name = f"{o.name}_lod{li}"
            bpy.context.collection.objects.link(dup)
            apply_decimate(dup, ratio)

# --- Texture optimization (optional, conservative):
# If tex_max > 0, attempt to pack images resized to tex_max.
# Requires PIL to be available in Blender's python, usually not. We'll skip if not present.
if tex_max and tex_max > 0:
    try:
        from PIL import Image
        import tempfile
        for img in bpy.data.images:
            if not img.filepath:
                continue
            fp = bpy.path.abspath(img.filepath)
            if not os.path.exists(fp):
                continue
            im = Image.open(fp)
            w, h = im.size
            mx = max(w, h)
            if mx <= tex_max:
                continue
            scale = tex_max / float(mx)
            nw, nh = max(1, int(w*scale)), max(1, int(h*scale))
            im2 = im.resize((nw, nh), Image.LANCZOS)
            # overwrite to temp and relink
            tmp = os.path.join(tempfile.gettempdir(), os.path.basename(fp))
            im2.save(tmp, optimize=True)
            img.filepath = tmp
            img.reload()
    except Exception:
        pass

# --- Export GLB
Path(out_path).parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=out_path,
    export_format="GLB",
    export_apply=True,
    export_yup=True,
    export_texcoords=True,
    export_normals=True,
    export_materials="EXPORT",
)
print(json.dumps({"ok": True, "exported": out_path}))
'''


def blender_run_headless(
    blender_exe: Path,
    script_text: str,
    script_args: List[str],
    addons_path: Optional[Path] = None,
) -> Dict[str, Any]:
    if not blender_exe.exists():
        raise SystemExit(f"Blender não encontrado em: {blender_exe}")

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        script_py = td_path / "aurion_blender_job.py"
        script_py.write_text(script_text, encoding="utf-8")

        env = os.environ.copy()
        # opcional: apontar pasta de addons (para Bonsai/BlenderBIM)
        if addons_path:
            env["BLENDER_USER_SCRIPTS"] = str(addons_path.parent)  # heurística comum
            # alguns setups usam:
            env.setdefault("BLENDER_SYSTEM_SCRIPTS", str(addons_path.parent))

        cmd = [str(blender_exe), "--background", "--python", str(script_py), "--"]
        cmd.extend(script_args)

        cp = run_cmd(cmd, env=env, check=False)
        ok = (cp.returncode == 0)
        return {
            "ok": ok,
            "engine": "blender",
            "returncode": cp.returncode,
            "stdout": cp.stdout[-4000:],
            "stderr": cp.stderr[-4000:],
            "cmd": cmd,
        }


def convert_ifc_to_glb_blender(
    input_ifc: Path,
    output_glb: Path,
    blender_exe: Path,
    addons_path: Optional[Path],
    enable_bonsai: bool,
    decimate_ratio: float = 0.0,
    lod_levels: int = 0,
    proxy: bool = False,
    tex_max: int = 0,
) -> Dict[str, Any]:
    output_glb.parent.mkdir(parents=True, exist_ok=True)
    args = [
        "--input", str(input_ifc),
        "--output", str(output_glb),
        "--decimate", str(decimate_ratio),
        "--lod_levels", str(lod_levels),
        "--proxy", "1" if proxy else "0",
        "--tex_max", str(tex_max),
        "--enable_bonsai", "1" if enable_bonsai else "0",
    ]
    r = blender_run_headless(blender_exe, BLENDER_EXPORT_SCRIPT_TEMPLATE, args, addons_path=addons_path)
    r.update({"input": str(input_ifc), "output": str(output_glb), "enable_bonsai": enable_bonsai})
    r["output_exists"] = output_glb.exists()
    r["ok"] = bool(r["ok"] and output_glb.exists())
    return r


# =============================================================================
# Optimization: GLB in Blender (decimate / proxy / LOD / texture)
# =============================================================================
def optimize_glb_with_blender(
    input_glb: Path,
    outdir: Path,
    blender_exe: Path,
    decimate_ratio: float,
    lod_levels: int,
    proxy: bool,
    tex_max: int,
) -> Dict[str, Any]:
    outdir.mkdir(parents=True, exist_ok=True)
    output_glb = outdir / (input_glb.stem + "_opt.glb")
    # usamos o mesmo script: ele importa glb e exporta glb
    args = [
        "--input", str(input_glb),
        "--output", str(output_glb),
        "--decimate", str(decimate_ratio),
        "--lod_levels", str(lod_levels),
        "--proxy", "1" if proxy else "0",
        "--tex_max", str(tex_max),
        "--enable_bonsai", "0",
    ]
    r = blender_run_headless(blender_exe, BLENDER_EXPORT_SCRIPT_TEMPLATE, args, addons_path=None)
    r.update({"input": str(input_glb), "output": str(output_glb)})
    r["output_exists"] = output_glb.exists()
    r["ok"] = bool(r["ok"] and output_glb.exists())
    return r


# =============================================================================
# CLI
# =============================================================================
def cmd_orch_ping(args: argparse.Namespace) -> int:
    orch = orch_from_env()
    try:
        data = orch.get("/health")
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e), "orch": orch.base_url}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps({"ok": True, "orch": orch.base_url, "health": data}, ensure_ascii=False, indent=2))
    return 0


def cmd_orch_discover(args: argparse.Namespace) -> int:
    orch = orch_from_env()
    engines: Dict[str, str] = {}
    for pair in args.engines:
        if "=" not in pair:
            raise SystemExit("Use formato nome=url, ex: vesta=http://127.0.0.1:7010")
        n, u = pair.split("=", 1)
        engines[n.strip()] = u.strip()

    res = orch_discover_and_register(orch, engines, register_endpoint=args.register_endpoint)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_jobs_submit(args: argparse.Namespace) -> int:
    orch = orch_from_env()
    payload = read_json_file(Path(args.payload))
    out = submit_job(orch, args.endpoint, payload)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_jobs_poll(args: argparse.Namespace) -> int:
    orch = orch_from_env()
    st = poll_job(orch, args.endpoint_get, args.job_id, timeout_s=args.timeout, poll_s=args.poll)
    print(json.dumps(st, ensure_ascii=False, indent=2))
    return 0


def cmd_convert_ifc2glb(args: argparse.Namespace) -> int:
    input_ifc = Path(args.input).resolve()
    output_glb = Path(args.output).resolve()
    if not input_ifc.exists():
        raise SystemExit(f"Arquivo não encontrado: {input_ifc}")

    if args.engine == "ifcconvert":
        res = convert_ifc_to_glb_ifcconvert(input_ifc, output_glb, extra=None)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 3

    if args.engine == "blender":
        blender_exe = Path(args.blender).resolve() if args.blender else Path(which_or_fail("blender"))
        addons_path = Path(args.blender_addons).resolve() if args.blender_addons else None
        res = convert_ifc_to_glb_blender(
            input_ifc=input_ifc,
            output_glb=output_glb,
            blender_exe=blender_exe,
            addons_path=addons_path,
            enable_bonsai=bool(args.enable_bonsai),
            decimate_ratio=float(args.decimate or 0.0),
            lod_levels=int(args.lod_levels or 0),
            proxy=bool(args.proxy),
            tex_max=int(args.tex_max or 0),
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 3

    raise SystemExit(f"Engine inválida: {args.engine}")


def cmd_optimize_glb(args: argparse.Namespace) -> int:
    input_glb = Path(args.input).resolve()
    if not input_glb.exists():
        raise SystemExit(f"Arquivo não encontrado: {input_glb}")
    outdir = Path(args.outdir).resolve()
    blender_exe = Path(args.blender).resolve() if args.blender else Path(which_or_fail("blender"))

    res = optimize_glb_with_blender(
        input_glb=input_glb,
        outdir=outdir,
        blender_exe=blender_exe,
        decimate_ratio=float(args.decimate),
        lod_levels=int(args.lod_levels),
        proxy=bool(args.proxy),
        tex_max=int(args.tex_max),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 3


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aurion_pipeline", description="Aurion BIM Pipeline/Worker CLI")
    p.add_argument("--verbose", action="store_true", help="Logs verbosos")

    sub = p.add_subparsers(dest="cmd", required=True)

    # orch
    orch = sub.add_parser("orch", help="Orchestrator helpers")
    orch_sub = orch.add_subparsers(dest="orch_cmd", required=True)

    ping = orch_sub.add_parser("ping", help="GET /health do orquestrador")
    ping.set_defaults(fn=cmd_orch_ping)

    disc = orch_sub.add_parser("discover", help="Descobre e tenta registrar engines")
    disc.add_argument("--engines", nargs="+", required=True, help="Lista nome=url (ex: vesta=http://127.0.0.1:7010)")
    disc.add_argument("--register-endpoint", default="/registry/engines/register", help="Endpoint de registro no orquestrador")
    disc.set_defaults(fn=cmd_orch_discover)

    # jobs
    jobs = sub.add_parser("jobs", help="Submeter/pollar jobs no orquestrador")
    jobs_sub = jobs.add_subparsers(dest="jobs_cmd", required=True)

    js = jobs_sub.add_parser("submit", help="POST job em endpoint do orquestrador")
    js.add_argument("--endpoint", required=True, help="Endpoint POST (ex: /vesta/jobs/submit)")
    js.add_argument("--payload", required=True, help="JSON file com payload")
    js.set_defaults(fn=cmd_jobs_submit)

    jp = jobs_sub.add_parser("poll", help="Poll job em endpoint GET")
    jp.add_argument("--endpoint-get", required=True, help="Endpoint GET com {job_id} (ex: /vesta/jobs/{job_id})")
    jp.add_argument("--job-id", required=True, help="ID do job")
    jp.add_argument("--timeout", type=int, default=120)
    jp.add_argument("--poll", type=float, default=1.0)
    jp.set_defaults(fn=cmd_jobs_poll)

    # convert
    conv = sub.add_parser("convert", help="Conversões (IFC/GLB/etc)")
    conv_sub = conv.add_subparsers(dest="conv_cmd", required=True)

    ifc2glb = conv_sub.add_parser("ifc2glb", help="Converte IFC para GLB")
    ifc2glb.add_argument("--input", required=True, help="IFC input")
    ifc2glb.add_argument("--output", required=True, help="GLB output")
    ifc2glb.add_argument("--engine", choices=["ifcconvert", "blender"], default="ifcconvert")
    ifc2glb.add_argument("--blender", default="", help="Caminho do blender.exe (se engine=blender)")
    ifc2glb.add_argument("--blender-addons", default="", help="Pasta addons Blender (para Bonsai/BlenderBIM)")
    ifc2glb.add_argument("--enable-bonsai", action="store_true", help="Tenta habilitar Bonsai/BlenderBIM no Blender")
    ifc2glb.add_argument("--decimate", type=float, default=0.0, help="Ratio decimate (0..1). Ex: 0.35")
    ifc2glb.add_argument("--lod-levels", type=int, default=0, help="Criar LODs (>=2)")
    ifc2glb.add_argument("--proxy", action="store_true", help="Criar proxies lowpoly")
    ifc2glb.add_argument("--tex-max", type=int, default=0, help="Max textura px (ex: 2048). Requer PIL no Blender.")
    ifc2glb.set_defaults(fn=cmd_convert_ifc2glb)

    # optimize
    opt = sub.add_parser("optimize", help="Otimizações de mesh/GLB")
    opt_sub = opt.add_subparsers(dest="opt_cmd", required=True)

    glb = opt_sub.add_parser("glb", help="Otimiza GLB via Blender headless")
    glb.add_argument("--input", required=True, help="GLB input")
    glb.add_argument("--outdir", required=True, help="Pasta de saída")
    glb.add_argument("--blender", default="", help="Caminho do blender.exe")
    glb.add_argument("--decimate", type=float, default=0.35, help="Ratio decimate (0..1)")
    glb.add_argument("--lod-levels", type=int, default=0, help="Criar LODs (>=2)")
    glb.add_argument("--proxy", action="store_true", help="Criar proxies lowpoly")
    glb.add_argument("--tex-max", type=int, default=0, help="Max textura px (ex: 2048). Requer PIL no Blender.")
    glb.set_defaults(fn=cmd_optimize_glb)

    return p


def main() -> int:
    hard_disable_proxy_env()
    parser = build_parser()
    args = parser.parse_args()
    setup_logging(args.verbose)

    try:
        return int(args.fn(args))
    except KeyboardInterrupt:
        LOG.warning("Interrompido.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())