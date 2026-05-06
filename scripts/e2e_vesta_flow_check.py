from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "libs") not in sys.path:
    sys.path.insert(0, str(ROOT / "libs"))
if str(ROOT / "apps" / "saturno") not in sys.path:
    sys.path.insert(0, str(ROOT / "apps" / "saturno"))


def _write_output(payload: dict[str, Any], output_path: Path | None) -> None:
    serialized = json.dumps(payload, indent=2, ensure_ascii=False)
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(serialized, encoding="utf-8")
    print(serialized)


def run_flow() -> dict[str, Any]:
    flow_id = uuid.uuid4().hex[:8]
    project_id = f"E2E_VESTA_{flow_id.upper()}"
    result: dict[str, Any] = {
        "flow_ok": False,
        "failed_step": "",
        "details": {
            "flow_id": flow_id,
            "project_id": project_id,
            "steps": {},
        },
    }

    with tempfile.TemporaryDirectory(prefix="aurion_e2e_vesta_") as temp_dir:
        temp_path = Path(temp_dir)
        os.environ["AURION_DATA_DIR"] = str(temp_path / "aurion_data")
        os.environ["PYTHONPATH"] = f"{ROOT};{ROOT / 'libs'};{ROOT / 'apps' / 'saturno'}"

        from fastapi.testclient import TestClient

        from apps.core.core_app import app as core_app
        from apps.orchestrator.orchestrator_app import app as orchestrator_app
        from apps.vesta.engine_vesta_app import app as vesta_app

        orchestrator = TestClient(orchestrator_app)
        vesta = TestClient(vesta_app)
        core = TestClient(core_app)

        revision_id = ""
        first_wall_id = f"WALL_A_{flow_id.upper()}"
        second_wall_id = f"WALL_B_{flow_id.upper()}"

        def step(name: str, action: Callable[[], dict[str, Any]]) -> dict[str, Any]:
            try:
                payload = action()
                result["details"]["steps"][name] = payload
                return payload
            except Exception as exc:  # pragma: no cover - exercised in runtime
                result["failed_step"] = name
                result["details"]["steps"][name] = {"ok": False, "error": str(exc)}
                raise

        def create_project() -> dict[str, Any]:
            response = orchestrator.post(
                "/projects",
                json={
                    "project_id": project_id,
                    "name": "Sprint 66 Flow Check",
                    "description": "Automated Vesta end-to-end validation",
                    "metadata": {"source": "sprint66_e2e"},
                },
            )
            response.raise_for_status()
            payload = response.json()
            if str(payload.get("id") or payload.get("project_id") or "") != project_id:
                raise RuntimeError(f"unexpected project id: {payload}")
            return {
                "ok": True,
                "status_code": response.status_code,
                "project": payload,
            }

        def create_revision() -> dict[str, Any]:
            nonlocal revision_id
            response = orchestrator.post(
                f"/projects/{project_id}/revisions/create",
                json={"description": "Flow check revision", "created_by": "codex"},
            )
            response.raise_for_status()
            payload = response.json()
            revision_id = str(payload.get("revision_id") or payload.get("id") or "")
            if not revision_id:
                raise RuntimeError(f"revision id missing: {payload}")
            return {
                "ok": True,
                "status_code": response.status_code,
                "revision": payload,
            }

        def open_vesta() -> dict[str, Any]:
            response = vesta.post(
                "/vesta/scene/default",
                json={
                    "project_id": project_id,
                    "create_default_grids": True,
                    "reset_existing": True,
                },
            )
            response.raise_for_status()
            payload = response.json()
            if not payload.get("ok", True):
                raise RuntimeError(f"default scene failed: {payload}")
            return {
                "ok": True,
                "status_code": response.status_code,
                "levels": len(payload.get("levels", [])),
                "grids": len(payload.get("grids", [])),
                "walls": len(payload.get("walls", [])),
            }

        def create_walls() -> dict[str, Any]:
            created_ids: list[str] = []
            wall_specs = [
                {
                    "id": first_wall_id,
                    "level_id": "L1",
                    "x1": 0.0,
                    "y1": 0.0,
                    "x2": 4.0,
                    "y2": 0.0,
                    "height_m": 2.8,
                    "thickness_m": 0.15,
                    "material": "Concrete Block",
                    "sinapi_code": "",
                },
                {
                    "id": second_wall_id,
                    "level_id": "L1",
                    "x1": 0.0,
                    "y1": 2.0,
                    "x2": 3.0,
                    "y2": 3.0,
                    "height_m": 2.8,
                    "thickness_m": 0.15,
                    "material": "Concrete Block",
                    "sinapi_code": "",
                },
            ]
            for wall_spec in wall_specs:
                response = vesta.post("/vesta/walls", json=wall_spec)
                response.raise_for_status()
                payload = response.json()
                created_ids.append(str(payload.get("item", {}).get("id") or wall_spec["id"]))
            return {
                "ok": True,
                "created_wall_ids": created_ids,
            }

        def move_wall() -> dict[str, Any]:
            response = vesta.post(
                "/vesta/grips/update",
                json={
                    "target_type": "wall",
                    "target_id": second_wall_id,
                    "grip_kind": "move",
                    "delta": [0.5, 0.5],
                },
            )
            response.raise_for_status()
            payload = response.json()
            if not payload.get("updated"):
                raise RuntimeError(f"wall move did not update: {payload}")
            return {
                "ok": True,
                "stability": payload.get("stability"),
                "confidence_score": payload.get("confidence_score"),
                "item": payload.get("item"),
            }

        def apply_parallel_constraint() -> dict[str, Any]:
            response = vesta.post(
                "/vesta/solver/apply",
                json={
                    "project_id": project_id,
                    "relationship": "parallel",
                    "target_id": second_wall_id,
                    "params": {
                        "wall_id_1": first_wall_id,
                        "wall_id_2": second_wall_id,
                    },
                },
            )
            response.raise_for_status()
            payload = response.json()
            if payload.get("stability") != "stable":
                raise RuntimeError(f"solver returned unstable state: {payload}")
            return {
                "ok": True,
                "confidence_score": payload.get("confidence_score"),
                "stability": payload.get("stability"),
                "constraint": payload.get("constraint"),
                "applied_constraints": payload.get("applied_constraints"),
            }

        def validate_solver() -> dict[str, Any]:
            response = vesta.get("/vesta/solver/state", params={"project_id": project_id})
            response.raise_for_status()
            payload = response.json()
            resolved_nodes = payload.get("resolved_nodes", {})
            second_wall = resolved_nodes.get(second_wall_id) or {}
            dy = abs(float(second_wall.get("y2", 0.0)) - float(second_wall.get("y1", 0.0)))
            if payload.get("stability") != "stable":
                raise RuntimeError(f"solver state unstable: {payload}")
            if payload.get("relationship_count", 0) < 1:
                raise RuntimeError(f"solver relationships missing: {payload}")
            if dy > 0.001:
                raise RuntimeError(f"parallel propagation not applied to second wall: {second_wall}")
            return {
                "ok": True,
                "confidence_score": payload.get("confidence_score"),
                "relationship_count": payload.get("relationship_count"),
                "applied_constraints": len(payload.get("applied_constraints", [])),
                "resolved_wall": second_wall,
                "solve_order": payload.get("solve_order", []),
            }

        def open_3d_view() -> dict[str, Any]:
            response = vesta.post(
                "/vesta/views/create",
                json={
                    "project_id": project_id,
                    "name": "3D Validation",
                    "view_type": "3d",
                    "section_box": True,
                    "isolate_element_ids": [first_wall_id, second_wall_id],
                },
            )
            response.raise_for_status()
            payload = response.json()
            created = payload.get("created_view") or payload.get("item") or {}
            if str(created.get("view_type") or "") != "3d":
                raise RuntimeError(f"3d view not created: {payload}")
            return {
                "ok": True,
                "view": created,
                "active_view_id": payload.get("active_view_id"),
            }

        def publish_architecture_delta() -> dict[str, Any]:
            nonlocal revision_id
            solver_state = vesta.get("/vesta/solver/state", params={"project_id": project_id})
            solver_state.raise_for_status()
            resolved_nodes = solver_state.json().get("resolved_nodes", {})
            timestamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            operations = []
            for wall_id in (first_wall_id, second_wall_id):
                wall = resolved_nodes.get(wall_id) or {}
                x1 = float(wall.get("x1", 0.0))
                y1 = float(wall.get("y1", 0.0))
                x2 = float(wall.get("x2", 0.0))
                y2 = float(wall.get("y2", 0.0))
                operations.append(
                    {
                        "operation": "upsert",
                        "element_id": wall_id,
                        "element": {
                            "id": wall_id,
                            "discipline": "architecture",
                            "element_type": "wall",
                            "ifc_class": "IfcWall",
                            "shared_element_id": wall_id,
                            "source_element_id": wall_id,
                            "params": {
                                "x1": x1,
                                "y1": y1,
                                "x2": x2,
                                "y2": y2,
                            },
                            "geometry_ref": {
                                "type": "line",
                                "start": [x1, y1, 0.0],
                                "end": [x2, y2, 0.0],
                            },
                            "bbox": {
                                "min_x": min(x1, x2),
                                "min_y": min(y1, y2),
                                "min_z": 0.0,
                                "max_x": max(x1, x2),
                                "max_y": max(y1, y2),
                                "max_z": 2.8,
                            },
                            "sinapi_code": None,
                            "lod_level": "LOD200",
                            "level_id": "L1",
                            "phase_id": None,
                            "related_element_ids": [],
                            "created_at": timestamp,
                            "updated_by": "architecture",
                            "compliance_status": "baseline_mapped",
                            "abnt_rules_applied": [],
                            "iso_rules_applied": [],
                            "impact_on_cost": "wall_quantities",
                            "impact_on_documentation": "plan_view",
                        },
                    }
                )

            response = orchestrator.post(
                f"/projects/{project_id}/publish",
                json={
                    "project_id": project_id,
                    "revision_id": revision_id,
                    "discipline": "architecture",
                    "delta": {
                        "discipline": "architecture",
                        "revision_id": revision_id,
                        "operations": operations,
                        "created_at": timestamp,
                        "created_by": "codex",
                        "timestamp": timestamp,
                        "delta_payload": {"source": "e2e_vesta_flow_check"},
                    },
                },
            )
            response.raise_for_status()
            payload = response.json()
            if not payload.get("success"):
                raise RuntimeError(f"discipline publish failed: {payload}")
            revision_id = str(payload.get("revision_id") or revision_id)
            return {
                "ok": True,
                "merged_elements": payload.get("merged_elements"),
                "discipline": payload.get("discipline"),
                "revision_id": revision_id,
            }

        def validate_propagation() -> dict[str, Any]:
            response = core.get(
                f"/core/propagation/{project_id}",
                params={"revision_id": revision_id},
            )
            response.raise_for_status()
            payload = response.json()
            if str(payload.get("revision_id") or "") != revision_id:
                raise RuntimeError(f"propagation revision mismatch: {payload}")
            return {
                "ok": bool(payload.get("ok")),
                "revision_id": payload.get("revision_id"),
                "relationship_count": payload.get("relationship_count", 0),
                "discipline_status": payload.get("discipline_status", {}),
                "error": payload.get("error"),
            }

        try:
            step("create_project", create_project)
            step("create_revision", create_revision)
            step("open_vesta", open_vesta)
            step("create_walls", create_walls)
            step("move_wall", move_wall)
            step("apply_parallel_constraint", apply_parallel_constraint)
            step("validate_solver", validate_solver)
            step("open_3d_view", open_3d_view)
            step("publish_architecture_delta", publish_architecture_delta)
            step("validate_propagation", validate_propagation)
        except Exception:
            return result

    result["flow_ok"] = True
    result["failed_step"] = ""
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Aurion BIM Vesta flow validation")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional JSON file to persist the result.",
    )
    args = parser.parse_args()

    payload: dict[str, Any]
    try:
        payload = run_flow()
    except Exception as exc:  # pragma: no cover - runtime safeguard
        payload = {
            "flow_ok": False,
            "failed_step": "bootstrap",
            "details": {
                "error": str(exc),
            },
        }
        _write_output(payload, args.output)
        return 1

    _write_output(payload, args.output)
    return 0 if payload.get("flow_ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
