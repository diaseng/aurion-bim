#!/bin/bash
# Mercurio v1 test examples
# Prerequisites: Make sure FastAPI app is running on http://localhost:8002

echo "=== Test 1: Health Check ==="
curl -X GET http://localhost:8002/mercurio/health
echo -e "\n"

echo "=== Test 2: Get Capabilities ==="
curl -X GET http://localhost:8002/mercurio/capabilities
echo -e "\n"

echo "=== Test 3: Create a minimal IFC content ==="
IFC_CONTENT="ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('IFC test'),2);
FILE_NAME('model','2026-03-04',('user'),(''),'Mercurio v1','');
FILE_SCHEMA(('IFC2X3'));
ENDSEC;
DATA;
#1 = IFCWALL('Wall-1',#0,#0,\$,'W1');
#2 = IFCSLAB('Slab-1',#0,#0,\$,'S1');
#3 = IFCDOOR('Door-1',#0,#0,\$,'D1');
#4 = IFCWINDOW('Window-1',#0,#0,\$,'W1');
ENDSEC;
END-ISO-10303-21;"

echo "=== Test 4: Import IFC from raw text ==="
RESPONSE=$(curl -s -X POST "http://localhost:8002/mercurio/import/ifc?filename=test_model.ifc" \
  -H "Content-Type: text/plain" \
  -d "$IFC_CONTENT")
echo "$RESPONSE"
IMPORT_ID=$(echo "$RESPONSE" | grep -o '"import_id":"[^"]*"' | cut -d'"' -f4)
echo "Import ID: $IMPORT_ID"
echo -e "\n"

if [ ! -z "$IMPORT_ID" ]; then
  echo "=== Test 5: Get import info ==="
  curl -X GET http://localhost:8002/mercurio/imports/$IMPORT_ID
  echo -e "\n"

  echo "=== Test 6: Get import manifest ==="
  curl -X GET http://localhost:8002/mercurio/imports/$IMPORT_ID/manifest
  echo -e "\n"
fi
