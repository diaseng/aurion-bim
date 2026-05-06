from __future__ import annotations

from apps.saturno.pricing import PricingResolver


class _MissingPriceDb:
    def get_price(self, month: str, uf: str, code: str):
        return None


def test_pricing_resolver_uses_fallback_catalog_for_demo_codes():
    resolver = PricingResolver(sinapi_db=_MissingPriceDb(), default_uf="SP")

    result = resolver.get_effective_price(
        {
            "id": "budget_walls",
            "name": "Walls (Area)",
            "unit": "m2",
            "sinapi_code": "SINAPI_001",
        },
        month="2026-03",
        uf="SP",
    )

    assert result["found"] is True
    assert result["source"] == "fallback_catalog"
    assert result["price"] == 150.0
    assert result["unit"] == "m2"
