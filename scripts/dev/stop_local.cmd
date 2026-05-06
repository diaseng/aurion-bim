@echo off
setlocal

powershell -NoProfile -ExecutionPolicy Bypass -Command "foreach ($port in 8000,5173,4173) { $ids = @(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique); foreach ($id in $ids) { if ($id) { Write-Host \"Stopping PID $id on port $port\"; Stop-Process -Id $id -Force -ErrorAction SilentlyContinue } } }"

endlocal
