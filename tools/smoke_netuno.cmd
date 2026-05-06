@echo off
echo Testing Netuno engine endpoints
curl http://127.0.0.1:8001/netuno/health
curl http://127.0.0.1:8001/netuno/capabilities
pause
