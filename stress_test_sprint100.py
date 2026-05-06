#!/usr/bin/env python3
"""
SPRINT 100: REALISTIC USAGE STRESS TEST
Tests AURION BIM for robustness under real user behavior
Focus: Errors, deletions, edits, iterations
"""

import json
import requests
import time
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
import sys

# Configuration
API_BASE = "http://localhost:3001/api"
PROJECT_ID = "test_project_sprint100"
REVISION_ID = "1"
MODULE = "interior"

@dataclass
class TestResult:
    name: str
    status: str  # "PASS", "FAIL", "ERROR"
    duration: float
    message: str = ""
    details: Dict = field(default_factory=dict)

class StressTestRunner:
    def __init__(self):
        self.results: List[TestResult] = []
        self.elements_created: List[str] = []
        self.start_time = datetime.now()
        
    def log(self, msg: str):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")
        
    def test_error_scenario_1_rapid_clicks(self) -> TestResult:
        """
        T1.1: Simulate user rapidly clicking delete button
        Expected: System handles gracefully, only one delete executes
        """
        test_name = "T1.1_Rapid_Clicks"
        self.log(f"Starting {test_name}...")
        start = time.time()
        
        try:
            # First create an element
            element = self._create_element("wall", x=0, y=0, width=3, height=2.5)
            element_id = element.get('id')
            self.elements_created.append(element_id)
            
            self.log(f"Created wall: {element_id}")
            
            # Simulate rapid delete clicks (3 rapid requests)
            responses = []
            for i in range(3):
                resp = requests.delete(
                    f"{API_BASE}/interior/{element_id}",
                    params={"project_id": PROJECT_ID, "revision_id": REVISION_ID}
                )
                responses.append(resp.status_code)
                self.log(f"  Click {i+1}: Status {resp.status_code}")
                time.sleep(0.05)  # 50ms between clicks
            
            # Expected: First delete succeeds (200 or 204), next two fail (404 or 400)
            if responses[0] in [200, 204]:
                if responses[1] in [404, 400, 409]:
                    # Successful - only first worked
                    duration = time.time() - start
                    return TestResult(
                        name=test_name,
                        status="PASS",
                        duration=duration,
                        message="First delete succeeded, subsequent clicks ignored (correct behavior)",
                        details={"responses": responses}
                    )
            
            duration = time.time() - start
            return TestResult(
                name=test_name,
                status="FAIL",
                duration=duration,
                message=f"Unexpected response sequence: {responses}",
                details={"responses": responses}
            )
            
        except Exception as e:
            duration = time.time() - start
            return TestResult(
                name=test_name,
                status="ERROR",
                duration=duration,
                message=f"Exception: {str(e)}"
            )
    
    def test_delete_scenario_2_delete_wall(self) -> TestResult:
        """
        T2.1: Delete wall element and verify it's removed from viewer
        """
        test_name = "T2.1_Delete_Wall"
        self.log(f"Starting {test_name}...")
        start = time.time()
        
        try:
            # Create wall
            wall = self._create_element("wall", x=1, y=0, width=4, height=2.5)
            wall_id = wall.get('id')
            self.elements_created.append(wall_id)
            self.log(f"Created wall: {wall_id}")
            
            # Verify it exists
            get_resp = requests.get(
                f"{API_BASE}/interior/{wall_id}",
                params={"project_id": PROJECT_ID, "revision_id": REVISION_ID}
            )
            if get_resp.status_code != 200:
                raise Exception(f"Wall not found after creation: {get_resp.status_code}")
            
            # Delete it
            del_resp = requests.delete(
                f"{API_BASE}/interior/{wall_id}",
                params={"project_id": PROJECT_ID, "revision_id": REVISION_ID}
            )
            
            if del_resp.status_code not in [200, 204]:
                raise Exception(f"Delete failed: {del_resp.status_code}")
            
            self.log(f"Deleted wall: {wall_id}")
            
            # Verify it's gone
            get_resp_after = requests.get(
                f"{API_BASE}/interior/{wall_id}",
                params={"project_id": PROJECT_ID, "revision_id": REVISION_ID}
            )
            
            if get_resp_after.status_code in [404, 400]:
                duration = time.time() - start
                return TestResult(
                    name=test_name,
                    status="PASS",
                    duration=duration,
                    message=f"Wall created, deleted successfully, verified removed",
                    details={"wall_id": wall_id}
                )
            else:
                duration = time.time() - start
                return TestResult(
                    name=test_name,
                    status="FAIL",
                    duration=duration,
                    message=f"Wall still exists after delete: {get_resp_after.status_code}"
                )
                
        except Exception as e:
            duration = time.time() - start
            return TestResult(
                name=test_name,
                status="ERROR",
                duration=duration,
                message=f"Exception: {str(e)}"
            )
    
    def test_edit_scenario_3_modify_position(self) -> TestResult:
        """
        T3.1: Edit wall position and verify update
        """
        test_name = "T3.1_Edit_Position"
        self.log(f"Starting {test_name}...")
        start = time.time()
        
        try:
            # Create wall at (0, 0)
            wall = self._create_element("wall", x=0, y=0, width=3, height=2.5)
            wall_id = wall.get('id')
            self.elements_created.append(wall_id)
            self.log(f"Created wall at (0, 0): {wall_id}")
            
            # Edit: move to (2, 3)
            edit_resp = requests.put(
                f"{API_BASE}/interior/{wall_id}",
                params={"project_id": PROJECT_ID, "revision_id": REVISION_ID},
                json={"x": 2, "y": 3, "width": 3, "height": 2.5}
            )
            
            if edit_resp.status_code not in [200, 201]:
                raise Exception(f"Edit failed: {edit_resp.status_code}")
            
            self.log(f"Edited wall position to (2, 3)")
            
            # Verify change persisted
            get_resp = requests.get(
                f"{API_BASE}/interior/{wall_id}",
                params={"project_id": PROJECT_ID, "revision_id": REVISION_ID}
            )
            
            if get_resp.status_code == 200:
                data = get_resp.json()
                if data.get('x') == 2 and data.get('y') == 3:
                    duration = time.time() - start
                    return TestResult(
                        name=test_name,
                        status="PASS",
                        duration=duration,
                        message="Wall position updated and persisted",
                        details={"wall_id": wall_id, "new_position": {"x": 2, "y": 3}}
                    )
            
            duration = time.time() - start
            return TestResult(
                name=test_name,
                status="FAIL",
                duration=duration,
                message="Edit did not persist"
            )
            
        except Exception as e:
            duration = time.time() - start
            return TestResult(
                name=test_name,
                status="ERROR",
                duration=duration,
                message=f"Exception: {str(e)}"
            )
    
    def test_iteration_scenario_4_create_delete_recreate(self) -> TestResult:
        """
        T4.1: Create, delete, recreate same element 3 times
        Verify system stability and no state corruption
        """
        test_name = "T4.1_Iterate_3x"
        self.log(f"Starting {test_name}...")
        start = time.time()
        
        try:
            cycle_results = []
            for cycle in range(3):
                self.log(f"  Cycle {cycle + 1}/3...")
                
                # Create
                wall = self._create_element("wall", x=cycle, y=0, width=3, height=2.5)
                wall_id = wall.get('id')
                cycle_results.append({"created": wall_id})
                
                # Wait a bit
                time.sleep(0.1)
                
                # Delete
                del_resp = requests.delete(
                    f"{API_BASE}/interior/{wall_id}",
                    params={"project_id": PROJECT_ID, "revision_id": REVISION_ID}
                )
                
                if del_resp.status_code not in [200, 204]:
                    raise Exception(f"Cycle {cycle} delete failed")
                
                cycle_results[-1]["deleted"] = True
            
            duration = time.time() - start
            return TestResult(
                name=test_name,
                status="PASS",
                duration=duration,
                message="3 create-delete cycles completed successfully",
                details={"cycles": cycle_results}
            )
            
        except Exception as e:
            duration = time.time() - start
            return TestResult(
                name=test_name,
                status="ERROR",
                duration=duration,
                message=f"Iteration failed: {str(e)}"
            )
    
    def test_large_scenario_5_create_many_elements(self) -> TestResult:
        """
        T5.1: Create 8+ walls and measure performance
        """
        test_name = "T5.1_Large_Project"
        self.log(f"Starting {test_name}...")
        start = time.time()
        
        try:
            for i in range(8):
                wall = self._create_element("wall", x=i, y=0, width=3, height=2.5)
                self.elements_created.append(wall.get('id'))
                self.log(f"  Created wall {i + 1}/8")
            
            duration = time.time() - start
            avg_per_element = duration / 8
            
            return TestResult(
                name=test_name,
                status="PASS",
                duration=duration,
                message=f"8 walls created in {duration:.2f}s (avg {avg_per_element:.2f}s/element)",
                details={"count": 8, "avg_time": avg_per_element}
            )
            
        except Exception as e:
            duration = time.time() - start
            return TestResult(
                name=test_name,
                status="ERROR",
                duration=duration,
                message=f"Exception: {str(e)}"
            )
    
    def _create_element(self, element_type: str, x: float, y: float, width: float, height: float) -> Dict:
        """Helper: Create element via API"""
        payload = {
            "type": element_type,
            "x": x,
            "y": y,
            "width": width,
            "height": height,
            "project_id": PROJECT_ID,
            "revision_id": REVISION_ID
        }
        
        resp = requests.post(
            f"{API_BASE}/interior",
            params={"project_id": PROJECT_ID, "revision_id": REVISION_ID},
            json=payload
        )
        
        if resp.status_code not in [200, 201]:
            raise Exception(f"Create failed: {resp.status_code} - {resp.text}")
        
        return resp.json()
    
    def cleanup(self):
        """Clean up created elements"""
        self.log("\nCleaning up created elements...")
        for element_id in self.elements_created:
            try:
                requests.delete(
                    f"{API_BASE}/interior/{element_id}",
                    params={"project_id": PROJECT_ID, "revision_id": REVISION_ID}
                )
                self.log(f"  Cleaned up: {element_id}")
            except:
                pass
    
    def run_all_tests(self):
        """Execute all stress tests"""
        self.log("=" * 60)
        self.log("SPRINT 100: REALISTIC USAGE STRESS TEST")
        self.log(f"Started: {self.start_time}")
        self.log("=" * 60)
        
        # Run tests
        self.results.append(self.test_error_scenario_1_rapid_clicks())
        self.results.append(self.test_delete_scenario_2_delete_wall())
        self.results.append(self.test_edit_scenario_3_modify_position())
        self.results.append(self.test_iteration_scenario_4_create_delete_recreate())
        self.results.append(self.test_large_scenario_5_create_many_elements())
        
        # Cleanup
        self.cleanup()
        
        # Report
        self.print_report()
    
    def print_report(self):
        """Print test report"""
        self.log("\n" + "=" * 60)
        self.log("TEST RESULTS")
        self.log("=" * 60)
        
        passed = sum(1 for r in self.results if r.status == "PASS")
        failed = sum(1 for r in self.results if r.status == "FAIL")
        errors = sum(1 for r in self.results if r.status == "ERROR")
        
        for result in self.results:
            status_icon = "✅" if result.status == "PASS" else "❌" if result.status == "FAIL" else "⚠️"
            self.log(f"\n{status_icon} {result.name}")
            self.log(f"   Status: {result.status}")
            self.log(f"   Time: {result.duration:.3f}s")
            self.log(f"   Message: {result.message}")
            if result.details:
                self.log(f"   Details: {result.details}")
        
        self.log("\n" + "=" * 60)
        self.log(f"SUMMARY: {passed} PASSED | {failed} FAILED | {errors} ERRORS | {len(self.results)} TOTAL")
        self.log("=" * 60)
        
        # Save to file
        self._save_report()
    
    def _save_report(self):
        """Save detailed report to JSON"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "test_results": [
                {
                    "name": r.name,
                    "status": r.status,
                    "duration": r.duration,
                    "message": r.message,
                    "details": r.details
                }
                for r in self.results
            ],
            "summary": {
                "total": len(self.results),
                "passed": sum(1 for r in self.results if r.status == "PASS"),
                "failed": sum(1 for r in self.results if r.status == "FAIL"),
                "errors": sum(1 for r in self.results if r.status == "ERROR")
            }
        }
        
        with open("SPRINT_100_STRESS_TEST_RESULTS.json", "w") as f:
            json.dump(report, f, indent=2)
        
        self.log(f"\nReport saved to: SPRINT_100_STRESS_TEST_RESULTS.json")

if __name__ == "__main__":
    runner = StressTestRunner()
    runner.run_all_tests()
