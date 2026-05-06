from __future__ import annotations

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
  db.upsert_composicao("2026-03", "COMP_WALL", "Parede estrutural", "m2", has_insumos=1, has_servicos=1, item_count=2)
  db.upsert_composition_item("2026-03", "COMP_WALL", "MAT_A", "Material", "kg", 5.0, "insumo")
  db.upsert_composition_item("2026-03", "COMP_WALL", "LAB_A", "Mao de obra", "h", 0.5, "servico")
  db.disconnect()


def test_saturno_budget_and_federation_flow(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  _prepare_saturno_databases(tmp_path)

  project = create_project("SATURNO_FLOW", "Saturno Flow")

  app = _load_saturno_app(tmp_path)
  client = TestClient(app)

  budget_response = client.post(
    "/saturno/budget/from_vesta",
    json={
      "month": "2026-03",
      "uf": "SP",
      "project_id": project.project_id,
      "scene": {
        "walls": [{"id": "W1", "x1": 0, "y1": 0, "x2": 5, "y2": 0, "height_m": 3.0}],
        "slabs": [{"id": "S1", "polygon": [[0, 0], [5, 0], [5, 4], [0, 4]]}],
        "doors": [{"id": "D1"}],
        "windows": [{"id": "WIN1"}],
      },
    },
  )
  assert budget_response.status_code == 200
  budget_payload = budget_response.json()
  assert budget_payload["ok"] is True
  assert budget_payload["totals"]["cost_subtotal"] > 0
  assert len(budget_payload["items"]) >= 3

  search_response = client.get("/saturno/sinapi/search?q=alvenaria&month=2026-03&uf=SP")
  assert search_response.status_code == 200
  assert search_response.json()["count"] >= 1

  publish_response = client.post(f"/saturno/projects/{project.project_id}/publish")
  assert publish_response.status_code == 200
  publish_payload = publish_response.json()
  assert publish_payload["success"] is True
  assert publish_payload["revision_id"] == "r0001"

  load_response = client.post(f"/saturno/projects/{project.project_id}/load")
  assert load_response.status_code == 200
  load_payload = load_response.json()
  assert load_payload["discipline"] == "saturno"
  assert load_payload["revision_id"] == publish_payload["revision_id"]
  assert load_payload["last_delta"]["delta_payload"]["total_cost"] > 0
