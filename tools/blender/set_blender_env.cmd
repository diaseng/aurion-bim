@echo off

if "%BLENDER_EXE%"=="" (
  for /f "delims=" %%I in ('where blender.exe 2^>nul') do (
    if "%BLENDER_EXE%"=="" set "BLENDER_EXE=%%I"
  )
)

if "%BLENDER_EXE%"=="" (
  echo BLENDER_EXE is not set and blender.exe was not found on PATH.
  echo Set BLENDER_EXE before running Blender jobs.
  exit /b 1
)

echo BLENDER_EXE=%BLENDER_EXE%
