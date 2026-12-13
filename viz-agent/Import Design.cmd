@echo off
setlocal
if "%~1"=="" (
  echo Drag a planner ZIP onto this launcher in File Explorer.
  pause
  exit /b 1
)
if /i not "%~x1"==".zip" exit /b 1
set "ROOT=%~dp0.."
set "PY=%ROOT%\.venv\Scripts\python.exe"
if not exist "%PY%" (
  set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
  set "PYTHONPATH=%ROOT%\.planner-deps"
)
set "OUT=%~dpn1-Blender"
if exist "%OUT%" set "OUT=%OUT%-%RANDOM%"
"%PY%" "%~dp0import_design.py" "%~f1" --output "%OUT%" --preview
if errorlevel 1 (
  echo Import failed. Check the message above and the Blender log if available.
  pause
  exit /b 1
)
echo Open the .blend in "%OUT%"
pause
