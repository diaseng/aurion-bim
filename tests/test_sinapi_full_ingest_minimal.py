"""
Test SINAPI Full Ingest with Minimal Fake XLSX Files

Tests the composition-based ingest pipeline with auto-generated test files.
"""

import tempfile
import json
import pytest
from pathlib import Path
from datetime import datetime
import sys

# Add tools to path for sinapi_ingest_full
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "tools"))
sys.path.insert(0, str(PROJECT_ROOT / "apps" / "saturno"))

from sinapi_db_full import SinapiDBFull


def create_test_xlsx_files(tmpdir):
    """Generate minimal XLSX files for testing."""
    try:
        import openpyxl
        from openpyxl.utils import get_column_letter
    except ImportError:
        pytest.skip("openpyxl not installed")
    
    # Create minimal test data
    month = "2026-01"
    xlsx_dir = Path(tmpdir) / "SINAPI-2026-01-formato-xlsx"
    xlsx_dir.mkdir(parents=True, exist_ok=True)
    
    # 1. insumos_2026-01.xlsx
    wb_insumos = openpyxl.Workbook()
    ws = wb_insumos.active
    ws.title = "Insumos"
    ws.append(["Código", "Descrição", "Unidade", "Tipo"])
    ws.append(["INSUMO_001", "Cimento CP-III", "kg", "material"])
    ws.append(["INSUMO_002", "Areia média", "m3", "material"])
    ws.append(["INSUMO_003", "Água", "l", "material"])
    wb_insumos.save(str(xlsx_dir / f"insumos_{month}.xlsx"))
    
    # 2. servicos_2026-01.xlsx
    wb_servicos = openpyxl.Workbook()
    ws = wb_servicos.active
    ws.title = "Serviços"
    ws.append(["Código", "Descrição", "Unidade"])
    ws.append(["SERV_001", "Pedreiro", "h"])
    ws.append(["SERV_002", "Encanador", "h"])
    ws.append(["SERV_003", "Eletricista", "h"])
    wb_servicos.save(str(xlsx_dir / f"servicos_{month}.xlsx"))
    
    # 3. precos_2026-01.xlsx (with UF columns)
    wb_precos = openpyxl.Workbook()
    ws = wb_precos.active
    ws.title = "Preços"
    ws.append(["Código", "Descrição", "Unidade", "SP", "RJ", "MG"])
    ws.append(["INSUMO_001", "Cimento CP-III", "kg", 0.45, 0.47, 0.46])
    ws.append(["INSUMO_002", "Areia média", "m3", 50.00, 52.00, 51.00])
    ws.append(["INSUMO_003", "Água", "l", 0.01, 0.01, 0.01])
    ws.append(["SERV_001", "Pedreiro", "h", 65.00, 70.00, 68.00])
    ws.append(["SERV_002", "Encanador", "h", 80.00, 85.00, 82.00])
    ws.append(["SERV_003", "Eletricista", "h", 90.00, 95.00, 92.00])
    wb_precos.save(str(xlsx_dir / f"precos_{month}.xlsx"))
    
    # 4. composicoes_2026-01.xlsx
    wb_composicoes = openpyxl.Workbook()
    ws = wb_composicoes.active
    ws.title = "Composições"
    ws.append(["Código", "Descrição", "Unidade", "Item1", "Coef1", "Item2", "Coef2"])
    ws.append(["COMP_001", "Alvenaria simples (m2)", "m2", "INSUMO_001", 30.0, "SERV_001", 0.5])
    ws.append(["COMP_002", "Concretagem (m3)", "m3", "INSUMO_002", 2.5, "SERV_002", 2.0])
    ws.append(["COMP_003", "Instalações (qto)", "qto", "SERV_003", 8.0, None, None])
    wb_composicoes.save(str(xlsx_dir / f"composicoes_{month}.xlsx"))
    
    return str(xlsx_dir), month


@pytest.fixture
def test_db():
    """Create test database."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        db = SinapiDBFull(str(db_path))
        db.connect()
        db.init_db()
        yield db
        db.disconnect()


def test_sinapi_full_ingest_init_db(test_db):
    """Test database initialization."""
    assert test_db.db_path.exists()


def test_sinapi_insumos_ingest(test_db):
    """Test insumo ingestion."""
    month = "2026-01"
    
    # Insert insumos
    test_db.upsert_insumo(month, "INSUMO_001", "Cimento CP-III", "kg", "material")
    test_db.upsert_insumo(month, "INSUMO_002", "Areia média", "m3", "material")
    
    # Retrieve
    ins1 = test_db.get_insumo(month, "INSUMO_001")
    assert ins1 is not None
    assert ins1["description"] == "Cimento CP-III"
    assert ins1["unit"] == "kg"


def test_sinapi_servicos_ingest(test_db):
    """Test servico ingestion."""
    month = "2026-01"
    
    # Insert servicos
    test_db.upsert_servico(month, "SERV_001", "Pedreiro", "h")
    test_db.upsert_servico(month, "SERV_002", "Encanador", "h")
    
    # Retrieve
    srv1 = test_db.get_servico(month, "SERV_001")
    assert srv1 is not None
    assert srv1["description"] == "Pedreiro"


def test_sinapi_precos_ingest(test_db):
    """Test price ingestion."""
    month = "2026-01"
    
    # Insert prices for different UFs
    test_db.upsert_preco(month, "SP", "INSUMO_001", "kg", 0.45, "precos.xlsx")
    test_db.upsert_preco(month, "RJ", "INSUMO_001", "kg", 0.47, "precos.xlsx")
    test_db.upsert_preco(month, "MG", "INSUMO_001", "kg", 0.46, "precos.xlsx")
    
    # Retrieve
    preco_sp = test_db.get_preco(month, "SP", "INSUMO_001")
    assert preco_sp is not None
    assert preco_sp["price"] == 0.45
    
    # List UFs
    ufs = test_db.list_ufs_for_month(month)
    assert "SP" in ufs
    assert "RJ" in ufs
    assert "MG" in ufs


def test_sinapi_composicoes_ingest(test_db):
    """Test composition ingestion."""
    month = "2026-01"
    
    # Insert composition
    test_db.upsert_composicao(
        month, "COMP_001", "Alvenaria simples (m2)", "m2",
        has_insumos=1, has_servicos=1, item_count=2
    )
    
    # Insert items in composition
    test_db.upsert_composition_item(
        month, "COMP_001", "INSUMO_001", "Cimento", "kg", 30.0, "insumo"
    )
    test_db.upsert_composition_item(
        month, "COMP_001", "SERV_001", "Pedreiro", "h", 0.5, "servico"
    )
    
    # Retrieve composition
    comp = test_db.get_composition(month, "COMP_001")
    assert comp is not None
    assert comp["description"] == "Alvenaria simples (m2)"
    
    # Retrieve composition items
    items = test_db.get_composition_items(month, "COMP_001")
    assert len(items) == 2


def test_compute_composition_cost(test_db):
    """Test composition cost computation with real data."""
    month = "2026-01"
    uf = "SP"
    
    # Setup: Insert prices and composition
    test_db.upsert_preco(month, uf, "INSUMO_001", "kg", 0.45, "precos.xlsx")
    test_db.upsert_preco(month, uf, "SERV_001", "h", 65.00, "precos.xlsx")
    
    test_db.upsert_composicao(month, "COMP_001", "Alvenaria simples", "m2")
    test_db.upsert_composition_item(month, "COMP_001", "INSUMO_001", "Cimento", "kg", 30.0, "insumo")
    test_db.upsert_composition_item(month, "COMP_001", "SERV_001", "Pedreiro", "h", 0.5, "servico")
    
    # Compute cost
    breakdown = test_db.compute_composition_cost(month, "COMP_001", uf)
    
    assert breakdown["ok"] is True
    assert breakdown["composition_code"] == "COMP_001"
    assert breakdown["total_cost"] > 0
    
    # Verify calculation
    # Expected: (30.0 * 0.45) + (0.5 * 65.0) = 13.5 + 32.5 = 46.0
    expected_cost = 46.0
    assert breakdown["total_cost"] == expected_cost


def test_compute_composition_cost_missing_prices(test_db):
    """Test composition cost with missing prices."""
    month = "2026-01"
    uf = "SP"
    
    # Setup composition without all prices
    test_db.upsert_preco(month, uf, "INSUMO_001", "kg", 0.45, "precos.xlsx")
    # NOTE: No price for SERV_001
    
    test_db.upsert_composicao(month, "COMP_002", "Mixed missing", "m2")
    test_db.upsert_composition_item(month, "COMP_002", "INSUMO_001", "Cimento", "kg", 30.0, "insumo")
    test_db.upsert_composition_item(month, "COMP_002", "SERV_001", "Pedreiro", "h", 0.5, "servico")
    
    # Compute cost
    breakdown = test_db.compute_composition_cost(month, "COMP_002", uf)
    
    # Should still return partial calculation
    assert breakdown["ok"] is True
    assert "SERV_001" in breakdown["missing_items"]
    # Cost should only include INSUMO_001: 30.0 * 0.45 = 13.5
    assert breakdown["total_cost"] == 13.5


def test_bulk_operations(test_db):
    """Test bulk insert operations."""
    month = "2026-01"
    
    # Bulk insert prices
    precos_list = [
        (month, "SP", "INSUMO_001", "kg", 0.45, "precos.xlsx"),
        (month, "SP", "INSUMO_002", "m3", 50.00, "precos.xlsx"),
        (month, "RJ", "INSUMO_001", "kg", 0.47, "precos.xlsx"),
        (month, "RJ", "INSUMO_002", "m3", 52.00, "precos.xlsx"),
    ]
    
    count = test_db.bulk_upsert_precos(precos_list)
    assert count == 4
    
    # Verify
    preco = test_db.get_preco(month, "SP", "INSUMO_001")
    assert preco["price"] == 0.45


def test_ingest_metadata(test_db):
    """Test ingest metadata recording."""
    month = "2026-01"
    
    # Record metadata
    test_db.set_ingest_metadata(
        month, "sinapi_insumos",
        rows_inserted=3,
        rows_updated=0,
        ingest_time_ms=100,
        errors=""
    )
    
    # Retrieve metadata
    metadata = test_db.get_ingest_metadata(month)
    assert "sinapi_insumos" in metadata
    assert metadata["sinapi_insumos"]["rows_inserted"] == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
