from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import requests
from fastapi.testclient import TestClient
from huggingface_hub import HfApi


ROOT = Path(__file__).resolve().parents[1]
DEPLOY_DIR = ROOT / "deploy" / "huggingface"
DEFAULT_REPO_ID = "cadeng/aurion-bim-demo"

IGNORE_NAMES = {
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".git",
    ".venv",
    "node_modules",
    "dist",
    "logs",
}


def _ignore_filter(_directory: str, names: list[str]) -> set[str]:
    ignored = {name for name in names if name in IGNORE_NAMES}
    ignored.update({name for name in names if name.endswith(".pyc") or name.endswith(".pyo")})
    return ignored


def _copy_path(source: Path, target: Path) -> None:
    if source.is_dir():
        shutil.copytree(source, target, ignore=_ignore_filter, dirs_exist_ok=True)
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def _smoke_local_bundle() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="aurion_hf_local_smoke_") as temp_dir:
        os.environ["AURION_DATA_DIR"] = str(Path(temp_dir) / "aurion_data")
        spec = importlib.util.spec_from_file_location("aurion_hf_demo_app", DEPLOY_DIR / "app.py")
        if not spec or not spec.loader:
            raise RuntimeError("Failed to load deploy/huggingface/app.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        client = TestClient(module.app)

        health = client.get("/api/health")
        project = client.get("/api/demo/project")
        demo = client.post("/api/demo/run", json={})

        if health.status_code != 200 or project.status_code != 200 or demo.status_code != 200:
            raise RuntimeError(
                f"Local smoke failed: health={health.status_code}, project={project.status_code}, demo={demo.status_code}"
            )

        return {
            "health": health.json(),
            "project": {
                "project_id": project.json().get("project_id"),
                "sales_readiness": project.json().get("sales_readiness"),
            },
            "demo": {
                "ok": demo.json().get("ok"),
                "sheet_count": ((demo.json().get("documentation") or {}).get("sheet_count")),
                "total_cost": ((demo.json().get("budget") or {}).get("total_cost")),
            },
        }


def _stage_space_bundle(stage_root: Path) -> dict[str, Any]:
    include_map = [
        (DEPLOY_DIR / "app.py", stage_root / "app.py"),
        (DEPLOY_DIR / "Dockerfile", stage_root / "Dockerfile"),
        (DEPLOY_DIR / "README.md", stage_root / "README.md"),
        (DEPLOY_DIR / "requirements.txt", stage_root / "requirements.txt"),
        (ROOT / "apps", stage_root / "apps"),
        (ROOT / "aurion_data", stage_root / "aurion_data"),
        (ROOT / "catalog", stage_root / "catalog"),
        (ROOT / "examples", stage_root / "examples"),
        (ROOT / "frontend" / "public", stage_root / "frontend" / "public"),
        (ROOT / "libs", stage_root / "libs"),
    ]

    for source, target in include_map:
        if not source.exists():
            raise FileNotFoundError(f"Missing required source for HF bundle: {source}")
        _copy_path(source, target)

    file_count = sum(1 for path in stage_root.rglob("*") if path.is_file())
    total_size_mb = round(sum(path.stat().st_size for path in stage_root.rglob("*") if path.is_file()) / (1024 * 1024), 2)
    return {
        "stage_root": str(stage_root),
        "file_count": file_count,
        "total_size_mb": total_size_mb,
    }


def _wait_for_endpoint(
    method: str,
    url: str,
    *,
    timeout_seconds: int,
    json_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    deadline = time.time() + timeout_seconds
    last_error = ""
    while time.time() < deadline:
        try:
            response = requests.request(method, url, json=json_payload, timeout=30)
            if response.status_code == 200:
                return {
                    "url": url,
                    "status_code": response.status_code,
                    "body_excerpt": response.text[:300],
                }
            last_error = f"status={response.status_code} body={response.text[:200]}"
        except Exception as exc:  # pragma: no cover - depends on runtime/network
            last_error = str(exc)
        time.sleep(10)
    raise RuntimeError(f"Timed out waiting for {url}: {last_error}")


def _request_json(
    method: str,
    url: str,
    *,
    json_payload: dict[str, Any] | None = None,
) -> tuple[requests.Response, dict[str, Any], str]:
    response = requests.request(method, url, json=json_payload, timeout=45)
    body_excerpt = response.text[:400]
    try:
        payload = response.json()
    except Exception:
        payload = {}
    return response, payload, body_excerpt


def _release_id_from_payload(payload: Any) -> str:
    if not isinstance(payload, dict):
        return ""
    release = payload.get("release")
    if not isinstance(release, dict):
        return ""
    return str(release.get("id") or "").strip()


def _release_snapshot(label: str, response: requests.Response, payload: dict[str, Any], body_excerpt: str) -> dict[str, Any]:
    return {
        "label": label,
        "status_code": response.status_code,
        "release_id": _release_id_from_payload(payload),
        "body_excerpt": body_excerpt,
    }


def _wait_for_remote_release(runtime_url: str, *, expected_release_id: str, timeout_seconds: int) -> dict[str, Any]:
    deadline = time.time() + timeout_seconds
    last_snapshot: dict[str, Any] = {}
    attempt = 0

    while time.time() < deadline:
        attempt += 1
        try:
            health_response, health_payload, health_excerpt = _request_json("GET", f"{runtime_url}/api/health")
            health_snapshot = _release_snapshot("health", health_response, health_payload, health_excerpt)
            last_snapshot["health"] = health_snapshot
            if health_response.status_code != 200 or health_snapshot["release_id"] != expected_release_id:
                time.sleep(10)
                continue

            project_response, project_payload, project_excerpt = _request_json("GET", f"{runtime_url}/api/demo/project")
            project_snapshot = _release_snapshot("demo_project", project_response, project_payload, project_excerpt)
            last_snapshot["demo_project"] = project_snapshot
            if project_response.status_code != 200 or project_snapshot["release_id"] != expected_release_id:
                time.sleep(10)
                continue

            run_response, run_payload, run_excerpt = _request_json("POST", f"{runtime_url}/api/demo/run", json_payload={})
            run_snapshot = _release_snapshot("demo_run", run_response, run_payload, run_excerpt)
            last_snapshot["demo_run"] = run_snapshot
            if run_response.status_code != 200 or run_snapshot["release_id"] != expected_release_id:
                time.sleep(10)
                continue

            return {
                "attempts": attempt,
                "validated_release_id": expected_release_id,
                "health": health_snapshot,
                "demo_project": project_snapshot,
                "demo_run": run_snapshot,
            }
        except Exception as exc:  # pragma: no cover - depends on runtime/network
            last_snapshot["error"] = str(exc)
            time.sleep(10)

    raise RuntimeError(
        "Timed out waiting for remote release "
        f"{expected_release_id} at {runtime_url}: {json.dumps(last_snapshot, ensure_ascii=False)[:1500]}"
    )


def publish(repo_id: str, commit_message: str, timeout_seconds: int) -> dict[str, Any]:
    api = HfApi()
    whoami = api.whoami()
    local_smoke = _smoke_local_bundle()
    expected_release_id = _release_id_from_payload(local_smoke.get("health"))

    with tempfile.TemporaryDirectory(prefix="aurion_hf_space_publish_") as temp_dir:
        stage_root = Path(temp_dir) / "space_bundle"
        stage_root.mkdir(parents=True, exist_ok=True)
        staged = _stage_space_bundle(stage_root)

        upload_result: dict[str, Any] = {
            "status": "uploaded",
            "error": None,
            "commit_url": None,
        }
        commit_info = None
        try:
            commit_info = api.upload_folder(
                repo_id=repo_id,
                repo_type="space",
                folder_path=str(stage_root),
                commit_message=commit_message,
            )
            upload_result["commit_url"] = getattr(commit_info, "commit_url", None) or str(commit_info)
        except Exception as exc:
            error_message = str(exc)
            timeout_like = any(
                token in error_message.lower()
                for token in ("504", "gateway time-out", "gateway timeout", "read timed out", "timed out")
            )
            upload_result = {
                "status": "uncertain_timeout" if timeout_like else "failed",
                "error": error_message,
                "commit_url": None,
            }
            if not timeout_like:
                raise

        runtime_url = f"https://{repo_id.replace('/', '-')}.hf.space"
        remote_checks = _wait_for_remote_release(
            runtime_url,
            expected_release_id=expected_release_id,
            timeout_seconds=timeout_seconds,
        )

        if upload_result["status"] == "uncertain_timeout":
            upload_result["status"] = "confirmed_after_timeout"

        return {
            "hf_publish": "success",
            "repo_id": repo_id,
            "runtime_url": runtime_url,
            "workflow_status": "pass",
            "authenticated_as": whoami.get("name") or whoami.get("fullname") or "unknown",
            "commit_url": upload_result.get("commit_url"),
            "upload_result": upload_result,
            "local_smoke": local_smoke,
            "expected_release_id": expected_release_id,
            "staged_bundle": staged,
            "remote_checks": remote_checks,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish Aurion HF demo and validate runtime")
    parser.add_argument("--repo-id", default=DEFAULT_REPO_ID)
    parser.add_argument("--commit-message", default="Sprint 70 publish: consolidation, platform completion and GA preparation")
    parser.add_argument("--timeout-seconds", type=int, default=900)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    try:
        payload = publish(args.repo_id, args.commit_message, args.timeout_seconds)
        status = 0
    except Exception as exc:  # pragma: no cover - depends on remote environment
        payload = {
            "hf_publish": "failed",
            "repo_id": args.repo_id,
            "workflow_status": "fail",
            "error": str(exc),
        }
        status = 1

    serialized = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized, encoding="utf-8")
    print(serialized)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
