from __future__ import annotations

import importlib.util
import os
import sqlite3
import sys
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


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


def test_saturno_ui_contract_endpoints(monkeypatch, tmp_path):
  monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
  _prepare_saturno_databases(tmp_path)

  app = _load_saturno_app(tmp_path)
  client = TestClient(app)

  search_response = client.get("/saturno/sinapi/search?q=alvenaria&month=2026-03&uf=SP")
  assert search_response.status_code == 200
  search_payload = search_response.json()
  assert search_payload["ok"] is True
  assert "items" in search_payload
  code = search_payload["items"][0]["code"]

  item_response = client.get(f"/saturno/sinapi/item/{code}?month=2026-03&uf=SP")
  assert item_response.status_code == 200
  item_payload = item_response.json()
  assert item_payload["item"]["code"] == code

  price_response = client.get(f"/saturno/sinapi/price?code={code}&month=2026-03&uf=SP")
  assert price_response.status_code == 200
  price_payload = price_response.json()
  assert price_payload["ok"] is True
  assert price_payload["price"] == 150.0

  composition_search = client.get("/saturno/sinapi/compositions/search?q=parede&month=2026-03")
  assert composition_search.status_code == 200
  composition_payload = composition_search.json()
  assert composition_payload["count"] >= 1

  composition_code = composition_payload["items"][0]["composition_code"]
  composition_detail = client.get(f"/saturno/sinapi/compositions/{composition_code}?month=2026-03&uf=SP")
  assert composition_detail.status_code == 200
  assert composition_detail.json()["ok"] is True

  composition_cost = client.post(
    "/saturno/cost/compute",
    json={"month": "2026-03", "uf": "SP", "composition_code": composition_code, "quantity": 2},
  )
  assert composition_cost.status_code == 200
  cost_payload = composition_cost.json()
  assert cost_payload["ok"] is True
  assert cost_payload["total_cost_per_unit"] > 0

  budget_response = client.post(
    "/saturno/budget/from_vesta",
    json={
      "month": "2026-03",
      "uf": "SP",
      "scene": {
        "walls": [{"id": "W1", "x1": 0, "y1": 0, "x2": 4, "y2": 0, "height_m": 3.0}],
        "slabs": [{"id": "S1", "polygon": [[0, 0], [4, 0], [4, 4], [0, 4]]}],
        "doors": [{"id": "D1"}],
        "windows": [{"id": "WIN1"}],
      },
    },
  )
  assert budget_response.status_code == 200
  budget_payload = budget_response.json()
  assert budget_payload["ok"] is True
  assert "totals" in budget_payload
  assert "items" in budget_payload
  assert all("id" in item and "price" in item and "total" in item for item in budget_payload["items"])
