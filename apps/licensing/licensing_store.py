from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Optional

from apps.licensing.license_model import LicenseModel


def get_licenses_path() -> Path:
    configured = os.getenv("AURION_LICENSES_PATH", "").strip()
    if configured:
        return Path(configured).expanduser()
    return Path(__file__).resolve().parents[2] / "data" / "licenses.json"


def _ensure_storage_file(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text("{}", encoding="utf-8")


def _read_all() -> Dict[str, Dict]:
    path = get_licenses_path()
    _ensure_storage_file(path)
    try:
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            return {}
        data = json.loads(raw)
        if isinstance(data, dict):
            return data
        return {}
    except Exception:
        return {}


def _write_all(payload: Dict[str, Dict]) -> None:
    path = get_licenses_path()
    _ensure_storage_file(path)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def load_license(tenant_id: str) -> Optional[LicenseModel]:
    normalized = (tenant_id or "").strip().lower()
    if not normalized:
        return None
    all_licenses = _read_all()
    row = all_licenses.get(normalized)
    if not isinstance(row, dict):
        return None
    return LicenseModel(**row)


def save_license(license_data: LicenseModel) -> LicenseModel:
    normalized = license_data.tenant_id.strip().lower()
    payload = _read_all()
    payload[normalized] = license_data.model_dump()
    _write_all(payload)
    return license_data


def list_licenses() -> List[LicenseModel]:
    payload = _read_all()
    rows: List[LicenseModel] = []
    for tenant_id, row in payload.items():
        if not isinstance(row, dict):
            continue
        try:
            model = LicenseModel(**row)
            if not model.tenant_id:
                model.tenant_id = str(tenant_id).strip().lower()
            rows.append(model)
        except Exception:
            continue
    return rows


def find_license_by_external_ids(
    customer_id: Optional[str] = None,
    subscription_id: Optional[str] = None,
    checkout_id: Optional[str] = None,
) -> Optional[LicenseModel]:
    target_customer = (customer_id or "").strip()
    target_subscription = (subscription_id or "").strip()
    target_checkout = (checkout_id or "").strip()
    if not (target_customer or target_subscription or target_checkout):
        return None

    for license_row in list_licenses():
        if target_customer and license_row.external_customer_id == target_customer:
            return license_row
        if target_subscription and license_row.external_subscription_id == target_subscription:
            return license_row
        if target_checkout and license_row.external_checkout_id == target_checkout:
            return license_row
    return None
