@echo off
echo Testing Vulcano engine
curl http://127.0.0.1:8001/vulcano/health
curl http://127.0.0.1:8001/vulcano/capabilities
pause
