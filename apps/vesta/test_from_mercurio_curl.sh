#!/bin/bash
# Vesta from_mercurio_import endpoint test examples

BASE_URL="http://localhost:8000"

# Prerequisites:
# 1. First import an IFC file with Mercurio:
#    curl -X POST "http://localhost:8002/mercurio/import/ifc?filename=test.ifc" \
#      -H "Content-Type: text/plain" \
#      -d "ISO-10303-21; ... END-ISO-10303-21;"
#    (This will return an import_id)
#
# 2. Then use that import_id with Vesta to build a scene

IMPORT_ID="550e8400-e29b-41d4-a716-446655440000"  # Replace with actual import_id from Mercurio

echo "=== Test 1: Health Check ==="
curl -X GET $BASE_URL/vesta/health
echo -e "\n"

echo "=== Test 2: Build scene from Mercurio import ==="
curl -X POST $BASE_URL/vesta/scene/from_mercurio_import \
  -H "Content-Type: application/json" \
  -d "{
    \"import_id\": \"$IMPORT_ID\",
    \"level_id\": \"L1\"
  }"
echo -e "\n"

echo "=== Test 3: Verify walls were created ==="
curl -X GET $BASE_URL/vesta/walls
echo -e "\n"

echo "=== Test 4: Verify slabs were created ==="
curl -X GET $BASE_URL/vesta/slabs
echo -e "\n"

echo "=== Test 5: Verify doors were created ==="
curl -X GET $BASE_URL/vesta/doors
echo -e "\n"

echo "=== Test 6: Verify windows were created ==="
curl -X GET $BASE_URL/vesta/windows
echo -e "\n"

echo "=== Test 7: Get scene summary ==="
curl -X GET $BASE_URL/vesta/scene/summary
echo -e "\n"
