#!/usr/bin/env python3
"""
Runtime validation script for /info and /capabilities endpoints.

Tests all engines to ensure they return the standardized response format.

Usage:
  python test_engine_endpoints.py [--engines apolo,flora,vesta] [--base-url http://localhost:8000]
"""

import asyncio
import sys
import argparse
from typing import Dict, List, Optional
from pathlib import Path
from dataclasses import dataclass
import json

try:
    import httpx
except ImportError:
    print("Error: httpx not installed. Install with: pip install httpx")
    sys.exit(1)


@dataclass
class EndpointTest:
    """Result of an endpoint test."""
    engine: str
    endpoint: str
    status: bool
    response: Optional[Dict] = None
    error: Optional[str] = None


class EngineEndpointValidator:
    """Validates engine endpoints against standardization requirements."""

    REQUIRED_INFO_FIELDS = {"service", "version", "ts", "data_dir", "artifacts_dir", "jobs_dir"}
    REQUIRED_CAPABILITIES_FIELDS = {"service", "version", "ts", "routes", "data_dir", "artifacts_dir"}
    VESTA_EXTRA_INFO_FIELDS = {"blender_enabled", "blender_exe"}

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip("/")
        self.client = httpx.Client(timeout=5.0)

    async def validate_info_endpoint(self, engine: str) -> EndpointTest:
        """Validate GET /{engine}/info endpoint."""
        endpoint = f"/{engine}/info"
        url = f"{self.base_url}{endpoint}"
        
        try:
            response = self.client.get(url)
            
            if response.status_code != 200:
                return EndpointTest(
                    engine=engine,
                    endpoint=endpoint,
                    status=False,
                    error=f"HTTP {response.status_code}"
                )
            
            data = response.json()
            
            # Check required fields
            missing_fields = self.REQUIRED_INFO_FIELDS - set(data.keys())
            if missing_fields:
                return EndpointTest(
                    engine=engine,
                    endpoint=endpoint,
                    status=False,
                    response=data,
                    error=f"Missing required fields: {missing_fields}"
                )
            
            # Validate service field format
            expected_service = f"engine_{engine}"
            if data.get("service") != expected_service:
                return EndpointTest(
                    engine=engine,
                    endpoint=endpoint,
                    status=False,
                    response=data,
                    error=f"Invalid service field. Expected '{expected_service}', got '{data.get('service')}'"
                )
            
            # For Vesta, check extra fields
            if engine == "vesta":
                extra_missing = self.VESTA_EXTRA_INFO_FIELDS - set(data.keys())
                if extra_missing:
                    return EndpointTest(
                        engine=engine,
                        endpoint=endpoint,
                        status=False,
                        response=data,
                        error=f"Vesta missing extra fields: {extra_missing}"
                    )
            
            return EndpointTest(
                engine=engine,
                endpoint=endpoint,
                status=True,
                response=data
            )
            
        except Exception as e:
            return EndpointTest(
                engine=engine,
                endpoint=endpoint,
                status=False,
                error=str(e)
            )

    async def validate_capabilities_endpoint(self, engine: str) -> EndpointTest:
        """Validate GET /{engine}/capabilities endpoint."""
        endpoint = f"/{engine}/capabilities"
        url = f"{self.base_url}{endpoint}"
        
        try:
            response = self.client.get(url)
            
            if response.status_code != 200:
                return EndpointTest(
                    engine=engine,
                    endpoint=endpoint,
                    status=False,
                    error=f"HTTP {response.status_code}"
                )
            
            data = response.json()
            
            # Check required fields
            missing_fields = self.REQUIRED_CAPABILITIES_FIELDS - set(data.keys())
            if missing_fields:
                return EndpointTest(
                    engine=engine,
                    endpoint=endpoint,
                    status=False,
                    response=data,
                    error=f"Missing required fields: {missing_fields}"
                )
            
            # Check that /info is in routes
            routes = data.get("routes", [])
            info_route = f"/{engine}/info (GET)" if engine != "vesta" else "/vesta/info (GET)"
            
            if not any(info_route in route for route in routes):
                return EndpointTest(
                    engine=engine,
                    endpoint=endpoint,
                    status=False,
                    response=data,
                    error=f"/{engine}/info (GET) not found in routes list"
                )
            
            return EndpointTest(
                engine=engine,
                endpoint=endpoint,
                status=True,
                response=data
            )
            
        except Exception as e:
            return EndpointTest(
                engine=engine,
                endpoint=endpoint,
                status=False,
                error=str(e)
            )

    async def validate_engine(self, engine: str) -> Dict[str, EndpointTest]:
        """Validate all endpoints for a single engine."""
        return {
            "info": await self.validate_info_endpoint(engine),
            "capabilities": await self.validate_capabilities_endpoint(engine),
        }

    async def validate_all(self, engines: List[str]) -> Dict[str, Dict[str, EndpointTest]]:
        """Validate all engines."""
        results = {}
        for engine in engines:
            results[engine] = await self.validate_engine(engine)
        return results

    def print_results(self, results: Dict[str, Dict[str, EndpointTest]]):
        """Pretty-print validation results."""
        print("\n" + "=" * 80)
        print("ENGINE ENDPOINT VALIDATION RESULTS")
        print("=" * 80)
        
        all_passed = True
        for engine in sorted(results.keys()):
            endpoints = results[engine]
            print(f"\n{engine.upper()}")
            print("-" * 40)
            
            for endpoint_name, test in endpoints.items():
                status_symbol = "✅" if test.status else "❌"
                print(f"  {status_symbol} {test.endpoint}")
                
                if not test.status:
                    print(f"     Error: {test.error}")
                    all_passed = False
                else:
                    if test.response:
                        fields = ", ".join(sorted(test.response.keys()))
                        print(f"     Fields: {fields}")
        
        print("\n" + "=" * 80)
        if all_passed:
            print("✅ ALL TESTS PASSED")
        else:
            print("❌ SOME TESTS FAILED")
        print("=" * 80 + "\n")
        
        return all_passed


async def main():
    parser = argparse.ArgumentParser(
        description="Validate engine endpoint standardization"
    )
    parser.add_argument(
        "--engines",
        default="apolo,flora,hermes,jupiter,lares,mercurio,minerva,naiade,netuno,saturno,stadium,topos,vulcano,vesta",
        help="Comma-separated list of engines to validate"
    )
    parser.add_argument(
        "--base-url",
        default="http://localhost:8000",
        help="Base URL for engine services"
    )
    
    args = parser.parse_args()
    
    engines = [e.strip() for e in args.engines.split(",")]
    
    validator = EngineEndpointValidator(base_url=args.base_url)
    results = await validator.validate_all(engines)
    all_passed = validator.print_results(results)
    
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    asyncio.run(main())
