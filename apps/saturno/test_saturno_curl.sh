#!/bin/bash
# Saturno v1 test examples
# Prerequisites: Make sure FastAPI app is running on http://localhost:8001

echo "=== Test 1: Health Check ==="
curl -X GET http://localhost:8001/saturno/health
echo -e "\n"

echo "=== Test 2: Get Capabilities ==="
curl -X GET http://localhost:8001/saturno/capabilities
echo -e "\n"

echo "=== Test 3: Get Pricebook ==="
curl -X GET http://localhost:8001/saturno/pricebook
echo -e "\n"

echo "=== Test 4: Estimate from scene_spec (2 walls, 1 slab, 1 door, 1 window) ==="
curl -X POST http://localhost:8001/saturno/estimate/from_scene_spec \
  -H "Content-Type: application/json" \
  -d '{
    "scene_spec": {
      "walls": [
        {"id": "W1", "x1": 0, "y1": 0, "x2": 10, "y2": 0, "height_m": 3.0},
        {"id": "W2", "x1": 10, "y1": 0, "x2": 10, "y2": 8, "height_m": 3.0}
      ],
      "slabs": [
        {"id": "S1", "polygon": [[0, 0], [10, 0], [10, 8], [0, 8]]}
      ],
      "doors": [
        {"id": "D1", "wall_id": "W1", "level_id": "L1"}
      ],
      "windows": [
        {"id": "WIN1", "wall_id": "W1", "level_id": "L1"}
      ]
    }
  }'
echo -e "\n"

echo "=== Test 5: Estimate from IFC (2 walls, 1 slab, 2 doors, 1 window) ==="
curl -X POST http://localhost:8001/saturno/estimate/from_ifc \
  -H "Content-Type: application/json" \
  -d '{
    "ifc_content": "IfcWall\nIfcWall\nIfcSlab\nIfcDoor\nIfcDoor\nIfcWindow"
  }'
echo -e "\n"

echo "=== Test 6: Estimate from IFC with URL ==="
curl -X POST http://localhost:8001/saturno/estimate/from_ifc \
  -H "Content-Type: application/json" \
  -d '{
    "ifc_url": "https://example.com/model.ifc"
  }'
echo -e "\n"
