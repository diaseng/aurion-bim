"""
Pricing Module

Provides price resolution with fallback strategies:
1. First try SINAPI database by code/month/state
2. Fall back to custom_price if item defines it
3. Return None if no price available (caller decides handling)

This ensures Saturno can work with or without SINAPI database.
"""

import os
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

try:
    from .sinapi_db import SinapiDB
except ImportError:
    from sinapi_db import SinapiDB


DEFAULT_PRICE_FALLBACKS: Dict[str, Dict[str, Any]] = {
    "SINAPI_001": {"price": 150.0, "unit": "m2", "description": "Parede alvenaria"},
    "SINAPI_002": {"price": 200.0, "unit": "m2", "description": "Concreto estrutural"},
    "SINAPI_003": {"price": 500.0, "unit": "un", "description": "Porta de madeira"},
    "SINAPI_004": {"price": 300.0, "unit": "un", "description": "Janela de aluminio"},
    "CUSTOM_ARCH_ROOF_LIGHT": {"price": 180.0, "unit": "m2", "description": "Cobertura leve"},
    "CUSTOM_ARCH_STAIR": {"price": 2200.0, "unit": "un", "description": "Escada de concreto"},
    "CUSTOM_STRUCT_FOUNDATION": {"price": 420.0, "unit": "m3", "description": "Fundacao em concreto armado"},
    "CUSTOM_ELEC_OUTLET": {"price": 95.0, "unit": "un", "description": "Ponto de tomada"},
    "CUSTOM_ELEC_LIGHT": {"price": 135.0, "unit": "un", "description": "Ponto de iluminacao"},
    "CUSTOM_ELEC_PANEL": {"price": 680.0, "unit": "un", "description": "Quadro de distribuicao"},
    "CUSTOM_ELEC_CONDUIT": {"price": 12.0, "unit": "m", "description": "Eletroduto"},
    "CUSTOM_HYD_PIPE": {"price": 16.0, "unit": "m", "description": "Tubulacao hidraulica"},
    "CUSTOM_HYD_FITTING": {"price": 24.0, "unit": "un", "description": "Conexao hidraulica"},
    "CUSTOM_HYD_FIXTURE": {"price": 260.0, "unit": "un", "description": "Louca ou metal sanitario"},
    "CUSTOM_HYD_PUMP": {"price": 1450.0, "unit": "un", "description": "Bomba hidraulica"},
    "CUSTOM_HYD_RESERVOIR": {"price": 890.0, "unit": "un", "description": "Reservatorio hidraulico"},
}


class PricingResolver:
    """
    Resolves effective price for cost estimation items.
    
    Strategy:
      1. If item has sinapi_code: query SINAPI database
      2. If SINAPI lookup fails: use item.custom_price if available
      3. Otherwise: return None (missing_price)
    """
    
    def __init__(self, sinapi_db: Optional[SinapiDB] = None, default_uf: str = "SP"):
        """
        Initialize pricing resolver.
        
        Args:
            sinapi_db: SinapiDB instance. If None, will try to auto-connect.
            default_uf: Default state code for lookups (e.g., "SP")
        """
        self.sinapi_db = sinapi_db
        self.default_uf = default_uf
        self._available = False
        
        # Try to initialize SINAPI DB if not provided
        if self.sinapi_db is None:
            try:
                self.sinapi_db = SinapiDB()
                self.sinapi_db.connect()
                self._available = True
            except Exception as e:
                print(f"[PRICING] Warning: SINAPI DB not available: {e}")
                self._available = False
        else:
            self._available = True
    
    @property
    def is_sinapi_available(self) -> bool:
        """Check if SINAPI database is available."""
        return self._available and self.sinapi_db is not None
    
    def get_effective_price(
        self,
        item: Dict[str, Any],
        month: Optional[str] = None,
        uf: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Resolve effective price for an item.
        
        Args:
            item: Item dict with fields: code, name, qty, unit, [sinapi_code], [custom_price]
            month: YYYY-MM format. If None, uses current month.
            uf: Brazilian state. If None, uses default_uf.
        
        Returns:
            Dict with keys:
              price: Final price (float or None)
              unit: Unit of measure (str)
              source: 'sinapi' | 'custom' | 'missing'
              reason: Explanation if missing_price
              sinapi_code: Original SINAPI code if queried
        
        Example:
            item = {"code": "W1", "name": "Wall", "qty": 30, "unit": "m2", "sinapi_code": "SINAPI_001"}
            result = resolver.get_effective_price(item, month="2026-01", uf="SP")
            # result = {"price": 150.0, "unit": "m2", "source": "sinapi", ...}
        """
        if month is None:
            month = datetime.now().strftime("%Y-%m")
        
        if uf is None:
            uf = self.default_uf
        
        unit = item.get("unit", "un")
        sinapi_code = item.get("sinapi_code")
        custom_price = item.get("custom_price")
        
        # Strategy 1: Try SINAPI first
        if sinapi_code and self.is_sinapi_available:
            try:
                price_info = self.sinapi_db.get_price(month=month, uf=uf, code=sinapi_code)
                if price_info and price_info.get("value") is not None:
                    return {
                        "price": price_info["value"],
                        "unit": price_info.get("unit", unit),
                        "source": "sinapi",
                        "sinapi_code": sinapi_code,
                        "description": price_info.get("description"),
                        "found": True,
                    }
            except Exception as e:
                print(f"[PRICING] Error querying SINAPI for {sinapi_code}: {e}")
        
        # Strategy 2: Fall back to custom price
        if custom_price is not None:
            return {
                "price": float(custom_price),
                "unit": unit,
                "source": "custom",
                "found": True,
            }

        # Strategy 3: Fall back to local safe catalog for demo-critical codes
        fallback_entry = DEFAULT_PRICE_FALLBACKS.get(str(sinapi_code or "").strip().upper())
        if fallback_entry:
            return {
                "price": float(fallback_entry["price"]),
                "unit": fallback_entry.get("unit", unit),
                "source": "fallback_catalog",
                "sinapi_code": sinapi_code,
                "description": fallback_entry.get("description"),
                "found": True,
            }

        # Strategy 4: No price available
        reason = "no_sinapi_or_custom"
        if sinapi_code and not self.is_sinapi_available:
            reason = "sinapi_unavailable"
        elif not sinapi_code:
            reason = "no_sinapi_code"
        
        return {
            "price": None,
            "unit": unit,
            "source": "missing",
            "found": False,
            "reason": reason,
            "sinapi_code": sinapi_code,
        }
    
    def get_prices_bulk(
        self,
        items: list,
        month: Optional[str] = None,
        uf: Optional[str] = None
    ) -> list:
        """
        Resolve prices for multiple items.
        
        Args:
            items: List of item dicts
            month: YYYY-MM format
            uf: Brazilian state
        
        Returns:
            List of price resolution results (same order as input)
        """
        return [
            self.get_effective_price(item, month=month, uf=uf)
            for item in items
        ]
    
    def search_sinapi(
        self,
        term: str,
        month: Optional[str] = None,
        uf: Optional[str] = None,
        limit: int = 20
    ) -> list:
        """
        Search SINAPI database.
        
        Args:
            term: Search term (e.g., "parede", "concreto")
            month: YYYY-MM format
            uf: Brazilian state
            limit: Max results to return
        
        Returns:
            List of matching SINAPI items
        """
        if not self.is_sinapi_available:
            return []
        
        if month is None:
            month = datetime.now().strftime("%Y-%m")
        
        if uf is None:
            uf = self.default_uf
        
        try:
            return self.sinapi_db.search(term=term, month=month, uf=uf, limit=limit)
        except Exception as e:
            print(f"[PRICING] Error searching SINAPI: {e}")
            return []
    
    def get_sinapi_stats(
        self,
        month: Optional[str] = None,
        uf: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get SINAPI database statistics."""
        if not self.is_sinapi_available:
            return {}
        
        if month is None:
            month = datetime.now().strftime("%Y-%m")
        
        if uf is None:
            uf = self.default_uf
        
        try:
            return self.sinapi_db.get_stats(month=month, uf=uf)
        except Exception as e:
            print(f"[PRICING] Error getting stats: {e}")
            return {}


# Global instance (lazy-loaded)
_global_resolver: Optional[PricingResolver] = None


def get_resolver(sinapi_db: Optional[SinapiDB] = None) -> PricingResolver:
    """Get or create global pricing resolver."""
    global _global_resolver
    if _global_resolver is None:
        _global_resolver = PricingResolver(sinapi_db=sinapi_db)
    return _global_resolver
