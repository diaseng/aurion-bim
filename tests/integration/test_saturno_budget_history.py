import importlib.util
import os
import sqlite3
import sys
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from apps.core.project_model import create_project


def _load_saturno_app(tmpdir: Path):
  project_root = Path(__file__).resolve().parents[2]
  saturno_dir = project_root / "apps" / "saturno"
  libs_dir = project_root / "libs"
  if str(saturno_dir) not in sys.path:
    sys.path.insert(0, str(saturno_dir))
  if str(libs_dir) not in sys.path:
    sys.path.insert(0, str(libs_dir))

  os.environ["AURION_DATA_DIR"] = str(tmpdir)

  module_name = f"engine_saturno_app_{uuid.uuid4().hex}"
  spec = importlib.util.spec_from_file_location(module_name, str(saturno_dir / "engine_saturno_app.py"))
  if spec is None or spec.loader is None:
    raise RuntimeError("Unable to load Saturno app")
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  module._reset_singletons()
  return module.app


def _load_orchestrator_app(tmpdir: Path):
  project_root = Path(__file__).resolve().parents[2]
  os.environ["AURION_DATA_DIR"] = str(tmpdir)

  module_name = f"orchestrator_app_{uuid.uuid4().hex}"
  spec = importlib.util.spec_from_file_location(module_name, str(project_root / "apps" / "orchestrator" / "orchestrator_app.py"))
  if spec is None or spec.loader is None:
    raise RuntimeError("Unable to load Orchestrator app")
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module.app


def _prepare_saturno_databases(base_dir: Path) -> None:
  sinapi_dir = base_dir / "sinapi" / "db"
  sinapi_dir.mkdir(parents=True, exist_ok=True)
  sqlite_path = sinapi_dir / "sinapi.sqlite"

  connection = sqlite3.connect(str(sqlite_path))
  cursor = connection.cursor()
  cursor.execute(
    """
    CREATE TABLE IF NOT EXISTS sinapi_prices (
      month TEXT NOT NULL,
      uf TEXT NOT NULL,
      code TEXT NOT NULL,
      description TEXT,
      unit TEXT,
      value REAL,
      source_file TEXT,
      inserted_at TEXT DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY (month, uf, code)
    )
    """
  )
  rows = [
    ("2026-03", "SP", "SINAPI_001", "Alvenaria estrutural", "m2", 150.0, "test"),
    ("2026-03", "SP", "SINAPI_002", "Laje macica", "m2", 220.0, "test"),
    ("2026-03", "SP", "SINAPI_003", "Porta de madeira", "un", 480.0, "test"),
    ("2026-03", "SP", "SINAPI_004", "Janela de aluminio", "un", 510.0, "test"),
  ]
  cursor.executemany(
    """
    INSERT OR REPLACE INTO sinapi_prices
    (month, uf, code, description, unit, value, source_file)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """,
    rows,
  )
  connection.commit()
  connection.close()

  from apps.saturno.sinapi_db_full import SinapiDBFull

  saturno_dir = base_dir / "saturno"
  saturno_dir.mkdir(parents=True, exist_ok=True)
  db = SinapiDBFull(str(saturno_dir / "saturno.db"))
  db.connect()
  db.init_db()
  db.upsert_preco("2026-03", "SP", "MAT_A", "kg", 50.0, "test")
  db.upsert_preco("2026-03", "SP", "LAB_A", "h", 90.0, "test")
  db.disconnect()


def test_saturno_budget_revisions_are_versioned(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  _prepare_saturno_databases(tmp_path)
  project = create_project("SAT_HISTORY", "Saturno History")

  saturno_app = _load_saturno_app(tmp_path)
  orchestrator_app = _load_orchestrator_app(tmp_path)
  saturno_client = TestClient(saturno_app)
  orchestrator_client = TestClient(orchestrator_app)

  first_budget = saturno_client.post(
    "/saturno/budget/from_vesta",
    json={
      "month": "2026-03",
      "uf": "SP",
      "project_id": project.project_id,
      "scene": {
        "walls": [{"id": "W1", "x1": 0, "y1": 0, "x2": 4, "y2": 0, "height_m": 3.0}],
        "slabs": [{"id": "S1", "polygon": [[0, 0], [4, 0], [4, 4], [0, 4]]}],
        "doors": [{"id": "D1"}],
        "windows": [{"id": "WIN1"}],
      },
    },
  )
  assert first_budget.status_code == 200
  first_publish = saturno_client.post(f"/saturno/projects/{project.project_id}/publish")
  assert first_publish.status_code == 200
  assert first_publish.json()["revision_id"] == "r0001"

  second_budget = saturno_client.post(
    "/saturno/budget/from_vesta",
    json={
      "month": "2026-03",
      "uf": "SP",
      "project_id": project.project_id,
      "scene": {
        "walls": [
          {"id": "W1", "x1": 0, "y1": 0, "x2": 4, "y2": 0, "height_m": 3.0},
          {"id": "W2", "x1": 0, "y1": 0, "x2": 6, "y2": 0, "height_m": 3.0},
        ],
        "slabs": [{"id": "S1", "polygon": [[0, 0], [6, 0], [6, 4], [0, 4]]}],
        "doors": [{"id": "D1"}, {"id": "D2"}],
        "windows": [{"id": "WIN1"}],
      },
    },
  )
  assert second_budget.status_code == 200
  second_publish = saturno_client.post(f"/saturno/projects/{project.project_id}/publish")
  assert second_publish.status_code == 200
  assert second_publish.json()["revision_id"] == "r0002"

  revisions_response = orchestrator_client.get(f"/projects/{project.project_id}/revisions")
  assert revisions_response.status_code == 200
  revisions_payload = [revision for revision in revisions_response.json() if revision["discipline"] == "saturno"]
  assert [revision["revision_id"] for revision in revisions_payload] == ["r0001", "r0002"]
  assert revisions_payload[0]["budget_snapshot"] is not None
  assert revisions_payload[0]["total_cost"] > 0
  assert revisions_payload[1]["total_cost"] > revisions_payload[0]["total_cost"]
  assert revisions_payload[1]["quantities"]["walls"]["area_m2"] > revisions_payload[0]["quantities"]["walls"]["area_m2"]
  assert "SINAPI_001" in revisions_payload[1]["sinapi_refs"]

  load_response = saturno_client.post(f"/saturno/projects/{project.project_id}/load")
  assert load_response.status_code == 200
  load_payload = load_response.json()
  assert load_payload["revision_id"] == "r0002"
  assert load_payload["last_delta"]["delta_payload"]["total_cost"] == revisions_payload[1]["total_cost"]
