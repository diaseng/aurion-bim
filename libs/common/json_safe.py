from __future__ import annotations
import json
from datetime import date, datetime
from decimal import Decimal
def json_safe(obj):
    if isinstance(obj, (datetime, date)): return obj.isoformat()
    if isinstance(obj, Decimal): return float(obj)
    return str(obj)
def dumps(data, **kw):
    return json.dumps(data, default=json_safe, ensure_ascii=False, **kw)
