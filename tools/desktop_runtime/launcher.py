from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Optional

from tools.desktop_runtime.runtime_logging import StructuredRunLogger, utc_now_iso


DEFAULT_ENTRYPOINT = "http://127.0.0.1:3000/?panel=hub"
DEFAULT_BACKEND_HEALTH = "http://127.0.0.1:8000/health"
DEFAULT_FRONTEND_HEALTH = "http://127.0.0.1:3000/aurion-runtime-config.js"
DEFAULT_STATUS_PATH = Path("logs") / "desktop" / "desktop_launcher.latest.json"
DEFAULT_MODULE_SEQUENCE = [
    "vesta",
    "vulcano",
    "jupiter",
    "netuno",
    "lares",
    "flora",
    "topos",
    "naiade",
    "apolo",
    "saturno",
    "mercurio",
    "minerva",
]


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Launch Aurion desktop workstation runtime.")
    parser.add_argument("--profile", choices=["safe", "full"], default="safe")
    parser.add_argument("--entrypoint", default=DEFAULT_ENTRYPOINT)
    parser.add_argument("--backend-health", default=DEFAULT_BACKEND_HEALTH)
    parser.add_argument("--frontend-health", default=DEFAULT_FRONTEND_HEALTH)
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--no-window", action="store_true")
    parser.add_argument("--keep-runtime", action="store_true")
    return parser.parse_args(argv)


def resolve_root() -> Path:
    candidates = [
        Path(str(os.getenv("AURION_INSTALL_ROOT", "")).strip()).expanduser() if os.getenv("AURION_INSTALL_ROOT") else None,
        Path(sys.executable).resolve().parent,
        Path(sys.executable).resolve().parent.parent,
        Path(__file__).resolve().parents[2],
        Path.cwd(),
    ]
    for candidate in candidates:
        if not candidate:
            continue
        if (candidate / "scripts" / "run_local_saas.ps1").exists():
            return candidate
    raise RuntimeError("Nao foi possivel localizar a raiz do runtime Aurion.")


def resolve_python(root: Path) -> str:
    candidates = [
        str(root / ".venv" / "Scripts" / "python.exe"),
        os.getenv("PYTHON_EXE", "").strip(),
        sys.executable,
        shutil.which("python") or "",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return str(Path(candidate).resolve())
    raise RuntimeError("Python nao encontrado para iniciar o runtime desktop.")


def as_repo_relative(root: Path, target: Path | None) -> str | None:
    if target is None:
        return None
    try:
        return target.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(target.resolve())


def read_json_file(path: Path | None) -> Optional[dict]:
    if path is None or not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def latest_file(root: Path, pattern: str) -> Path | None:
    matches = sorted(root.glob(pattern), key=lambda item: item.stat().st_mtime, reverse=True)
    return matches[0] if matches else None


def read_version(root: Path) -> str:
    version_path = root / "VERSION"
    if not version_path.exists():
        return "v0.0.0"
    value = version_path.read_text(encoding="utf-8").splitlines()
    first = value[0].strip() if value else ""
    return first or "v0.0.0"


def read_install_manifest(root: Path) -> Optional[dict]:
    manifest_path = root / "install_manifest.json"
    return read_json_file(manifest_path)


def summarize_update(update_payload: Optional[dict]) -> dict:
    if not update_payload:
        return {
            "status": "not_checked",
            "message": "Nenhum update local executado ainda.",
            "last_run": None,
            "version_before": None,
            "version_after": None,
        }
    steps = update_payload.get("steps") or []
    has_error = any(str(step.get("status")) == "error" for step in steps if isinstance(step, dict))
    has_restart = any(str(step.get("name")) == "restart_runtime" and str(step.get("status")) == "ok" for step in steps if isinstance(step, dict))
    if has_error:
        status = "attention"
        message = "Ultimo update registrou erro; revisar o report antes do proximo launch."
    elif has_restart:
        status = "ready"
        message = "Ultimo update aplicou build e reinicio do runtime."
    else:
        status = "partial"
        message = "Update registrado sem reinicio completo do runtime."
    return {
        "status": status,
        "message": message,
        "last_run": update_payload.get("generated_at"),
        "version_before": update_payload.get("version_before"),
        "version_after": update_payload.get("version_after"),
        "profile": update_payload.get("profile"),
    }


def summarize_modules(runtime_state: Optional[dict]) -> list[dict]:
    expected = runtime_state.get("expected_modules") if isinstance(runtime_state, dict) else None
    if isinstance(expected, list) and expected:
        modules = []
        for item in expected:
            if not isinstance(item, dict):
                continue
            modules.append(
                {
                    "module": str(item.get("module") or item.get("name") or "module"),
                    "name": str(item.get("name") or item.get("module") or "module"),
                    "base_url": item.get("base_url"),
                    "status": "available",
                }
            )
        return modules
    return [{"module": name, "name": name, "base_url": None, "status": "declared"} for name in DEFAULT_MODULE_SEQUENCE]


def summarize_system_status(phase: str, runtime_state: Optional[dict], error: str | None) -> dict:
    runtime_readiness = str((runtime_state or {}).get("readiness") or "starting")
    frontend_status = "ready" if phase in {"ready", "headless_ready", "window_opened", "ready_no_browser", "window_closed", "runtime_stopped"} else "starting"
    backend_status = frontend_status
    launcher_status = "attention" if error else ("ready" if frontend_status == "ready" else "starting")
    return {
        "launcher": launcher_status,
        "runtime": runtime_readiness,
        "frontend": frontend_status,
        "backend": backend_status,
        "message": error or f"Launcher em fase {phase}.",
    }


def recovery_suggestions(phase: str, error: str | None, runtime_state: Optional[dict]) -> list[str]:
    suggestions: list[str] = []
    if error:
        suggestions.append("Revise o erro registrado no desktop launcher e no ultimo snapshot de readiness.")
        suggestions.append("Execute update_aurion.cmd para rebuild local antes de tentar um novo launch.")
    if phase in {"starting", "runtime_started"}:
        suggestions.append("Aguarde os health checks de backend e frontend antes de concluir que houve falha.")
    if runtime_state is None:
        suggestions.append("Se o status de runtime estiver vazio, valide scripts/run_local_saas.ps1 ou rode o launcher em modo headless.")
    return suggestions[:3]


def write_launcher_status(
    *,
    root: Path,
    logger: StructuredRunLogger,
    phase: str,
    profile: str,
    command: list[str],
    python_exe: str,
    entrypoint: str,
    backend_health: str,
    frontend_health: str,
    window_mode: str,
    error: str | None = None,
    first_run: bool = False,
    extra: Optional[dict] = None,
) -> Path:
    runtime_state_path = latest_file(root, "logs/runtime.*.state.json")
    latest_update_path = latest_file(root, "logs/updates/update_*.json")
    runtime_state = read_json_file(runtime_state_path)
    latest_update = read_json_file(latest_update_path)
    install_manifest = read_install_manifest(root)
    version = read_version(root)
    payload = {
        "generated_at": utc_now_iso(),
        "phase": phase,
        "ok": error is None and phase not in {"error"},
        "version": version,
        "profile": profile,
        "root": str(root),
        "entrypoint": entrypoint,
        "backend_health": backend_health,
        "frontend_health": frontend_health,
        "window_mode": window_mode,
        "runtime_command": command,
        "python_exe": python_exe,
        "launcher_log": as_repo_relative(root, logger.path),
        "runtime_state_file": as_repo_relative(root, runtime_state_path),
        "runtime_state": runtime_state,
        "latest_update_file": as_repo_relative(root, latest_update_path),
        "latest_update": latest_update,
        "update_summary": summarize_update(latest_update),
        "modules_available": summarize_modules(runtime_state),
        "system_status": summarize_system_status(phase, runtime_state, error),
        "install_manifest": install_manifest,
        "first_run": first_run,
        "first_run_experience": {
            "welcome": "Bem-vindo ao Aurion BIM Desktop.",
            "cta": "Criar primeiro projeto",
            "entry_surface": entrypoint,
        },
        "launch_flow": [
            {"step": "install", "status": "done" if install_manifest else "workspace"},
            {"step": "configure", "status": "done" if (root / "frontend" / "dist" / "aurion-runtime-config.js").exists() else "pending"},
            {"step": "launch", "status": phase},
        ],
        "operator_guide": as_repo_relative(root, root / "docs" / "manuals" / "local_installer_and_update_flow.md"),
        "update_command": as_repo_relative(root, root / "update_aurion.cmd"),
        "desktop_entry_command": as_repo_relative(root, root / "run_aurion_desktop.cmd"),
        "safe_launcher_command": as_repo_relative(root, root / "run_aurion.cmd"),
        "full_launcher_command": as_repo_relative(root, root / "run_aurion_full.cmd"),
        "recovery_suggestions": recovery_suggestions(phase, error, runtime_state),
        "error": error,
    }
    if extra:
        payload.update(extra)

    status_path = root / DEFAULT_STATUS_PATH
    status_path.parent.mkdir(parents=True, exist_ok=True)
    status_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.emit("desktop_status_snapshot", status_path=as_repo_relative(root, status_path), phase=phase, ok=payload["ok"])
    return status_path


def write_runtime_config(root: Path, api_base_url: str) -> Path:
    dist_dir = root / "frontend" / "dist"
    index_path = dist_dir / "index.html"
    if not index_path.exists():
        raise RuntimeError(f"Frontend estatico ausente em {dist_dir}. Execute update_aurion.cmd ou npm run build.")
    config_path = dist_dir / "aurion-runtime-config.js"
    payload = {
        "apiBaseUrl": api_base_url,
        "desktopMode": True,
        "runtimeMode": "desktop",
        "generatedAt": utc_now_iso(),
    }
    config_path.write_text(
        f"window.__AURION_RUNTIME_CONFIG__ = Object.assign(window.__AURION_RUNTIME_CONFIG__ || {{}}, {json.dumps(payload, ensure_ascii=False)});\n",
        encoding="utf-8",
    )
    return config_path


def wait_for_url(url: str, timeout_seconds: int, logger: StructuredRunLogger, name: str) -> None:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                if response.status < 500:
                    logger.emit("health_ready", name=name, url=url, status=response.status)
                    return
        except Exception as exc:  # pragma: no cover - runtime polling path
            logger.emit("health_retry", name=name, url=url, error=str(exc))
            time.sleep(1)
            continue
        time.sleep(1)
    raise RuntimeError(f"{name} nao respondeu em {url} dentro de {timeout_seconds}s.")


def choose_browser_executable() -> Optional[str]:
    candidates = [
        shutil.which("msedge.exe"),
        shutil.which("chrome.exe"),
        shutil.which("msedge"),
        shutil.which("chrome"),
    ]
    for candidate in candidates:
        if candidate:
            return candidate
    return None


def open_desktop_window(root: Path, url: str, logger: StructuredRunLogger) -> Optional[subprocess.Popen[str]]:
    browser = choose_browser_executable()
    if not browser:
        logger.emit("window_launch_skipped", reason="browser_not_found", url=url)
        return None
    profile_dir = root / "logs" / "desktop" / "browser_profile"
    profile_dir.mkdir(parents=True, exist_ok=True)
    args = [
        browser,
        f"--app={url}",
        f"--user-data-dir={profile_dir}",
        "--window-size=1600,980",
        "--disable-session-crashed-bubble",
    ]
    logger.emit("window_launch", browser=browser, args=args)
    return subprocess.Popen(args)


def stop_runtime(root: Path, logger: StructuredRunLogger) -> None:
    stop_script = root / "scripts" / "stop_aurion.ps1"
    if not stop_script.exists():
        logger.emit("stop_skipped", reason="stop_script_missing")
        return
    command = ["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", str(stop_script)]
    logger.emit("stop_runtime", command=command)
    subprocess.run(command, cwd=root, check=False)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    root = resolve_root()
    logger = StructuredRunLogger(root / "logs" / "desktop" / f"desktop_launcher.{int(time.time())}.jsonl")
    python_exe = resolve_python(root)
    first_run = not (root / DEFAULT_STATUS_PATH).exists()
    write_runtime_config(root, "http://127.0.0.1:8000")

    command = [
        "powershell.exe",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(root / "scripts" / "run_local_saas.ps1"),
        "-Profile",
        args.profile,
        "-FrontendMode",
        "static",
        "-NoBrowser",
    ]
    env = os.environ.copy()
    env["PYTHON_EXE"] = python_exe
    env.setdefault("AURION_DEV_MODE", "true")
    env.setdefault("AURION_DESKTOP_MODE", "true")
    logger.emit("desktop_launch_start", root=str(root), command=command, python_exe=python_exe)
    window_mode = "headless" if args.no_window else "app"
    write_launcher_status(
        root=root,
        logger=logger,
        phase="starting",
        profile=args.profile,
        command=command,
        python_exe=python_exe,
        entrypoint=args.entrypoint,
        backend_health=args.backend_health,
        frontend_health=args.frontend_health,
        window_mode=window_mode,
        first_run=first_run,
        extra={"keep_runtime": args.keep_runtime},
    )

    try:
        subprocess.run(command, cwd=root, env=env, check=True)
        write_launcher_status(
            root=root,
            logger=logger,
            phase="runtime_started",
            profile=args.profile,
            command=command,
            python_exe=python_exe,
            entrypoint=args.entrypoint,
            backend_health=args.backend_health,
            frontend_health=args.frontend_health,
            window_mode=window_mode,
            first_run=first_run,
        )

        wait_for_url(args.backend_health, args.timeout, logger, "backend")
        wait_for_url(args.frontend_health, args.timeout, logger, "frontend")

        write_launcher_status(
            root=root,
            logger=logger,
            phase="ready",
            profile=args.profile,
            command=command,
            python_exe=python_exe,
            entrypoint=args.entrypoint,
            backend_health=args.backend_health,
            frontend_health=args.frontend_health,
            window_mode=window_mode,
            first_run=first_run,
        )

        if args.no_window:
            logger.emit("desktop_runtime_ready", entrypoint=args.entrypoint, mode="headless")
            write_launcher_status(
                root=root,
                logger=logger,
                phase="headless_ready",
                profile=args.profile,
                command=command,
                python_exe=python_exe,
                entrypoint=args.entrypoint,
                backend_health=args.backend_health,
                frontend_health=args.frontend_health,
                window_mode=window_mode,
                first_run=first_run,
            )
            return 0

        browser_process = open_desktop_window(root, args.entrypoint, logger)
        if browser_process is None:
            write_launcher_status(
                root=root,
                logger=logger,
                phase="ready_no_browser",
                profile=args.profile,
                command=command,
                python_exe=python_exe,
                entrypoint=args.entrypoint,
                backend_health=args.backend_health,
                frontend_health=args.frontend_health,
                window_mode="browser_unavailable",
                first_run=first_run,
            )
            return 0

        write_launcher_status(
            root=root,
            logger=logger,
            phase="window_opened",
            profile=args.profile,
            command=command,
            python_exe=python_exe,
            entrypoint=args.entrypoint,
            backend_health=args.backend_health,
            frontend_health=args.frontend_health,
            window_mode=window_mode,
            first_run=first_run,
            extra={"browser_pid": browser_process.pid},
        )

        browser_process.wait()
        logger.emit("desktop_window_closed", returncode=browser_process.returncode)
        write_launcher_status(
            root=root,
            logger=logger,
            phase="window_closed",
            profile=args.profile,
            command=command,
            python_exe=python_exe,
            entrypoint=args.entrypoint,
            backend_health=args.backend_health,
            frontend_health=args.frontend_health,
            window_mode=window_mode,
            first_run=first_run,
            extra={"window_returncode": browser_process.returncode},
        )
        if not args.keep_runtime:
            stop_runtime(root, logger)
            write_launcher_status(
                root=root,
                logger=logger,
                phase="runtime_stopped",
                profile=args.profile,
                command=command,
                python_exe=python_exe,
                entrypoint=args.entrypoint,
                backend_health=args.backend_health,
                frontend_health=args.frontend_health,
                window_mode=window_mode,
                first_run=first_run,
            )
        return 0
    except Exception as exc:
        write_launcher_status(
            root=root,
            logger=logger,
            phase="error",
            profile=args.profile,
            command=command,
            python_exe=python_exe,
            entrypoint=args.entrypoint,
            backend_health=args.backend_health,
            frontend_health=args.frontend_health,
            window_mode=window_mode,
            first_run=first_run,
            error=str(exc),
        )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
