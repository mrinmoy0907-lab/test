@echo off
setlocal EnableDelayedExpansion
title Delhi CUO - National Spatial Grid Use-Case Solution
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8

echo ======================================================================
echo   Delhi CUO - National Spatial Grid Use-Case Solution
echo   UC1 River ^& Watershed  ^|  UC5 TOD ^& Metro  ^|  UC6 Utility Networks
echo ======================================================================
echo.

rem ---------- 1. find Python 3.9+ ----------
set "PY="
where py >nul 2>nul && (py -3 -c "import sys; sys.exit(0 if sys.version_info>=(3,9) else 1)" >nul 2>nul && set "PY=py -3")
if not defined PY (
  where python >nul 2>nul && (python -c "import sys; sys.exit(0 if sys.version_info>=(3,9) else 1)" >nul 2>nul && set "PY=python")
)
if not defined PY (
  echo [!] Python 3.9 or newer was not found.
  echo     Install it from https://www.python.org/downloads/  ^(tick "Add python.exe to PATH"^)
  echo     and run this file again.
  echo.
  echo     Opening the PRE-COMPUTED dashboard that ships with this package ...
  start "" "%~dp0web\index.html"
  pause
  exit /b 1
)
echo [1/4] Using Python: %PY%

rem ---------- 2. private virtual environment ----------
if not exist ".venv\Scripts\python.exe" (
  echo [2/4] Creating virtual environment .venv  ^(first run only^) ...
  %PY% -m venv .venv
  if errorlevel 1 goto :venvfail
)
set "VPY=%~dp0.venv\Scripts\python.exe"

rem ---------- 3. dependencies ----------
"%VPY%" -c "import numpy, pandas, shapely, openpyxl" >nul 2>nul
if errorlevel 1 (
  echo [3/4] Installing libraries ^(numpy, pandas, shapely, openpyxl^) - needs internet, first run only ...
  "%VPY%" -m pip install --upgrade pip --quiet
  "%VPY%" -m pip install -r requirements.txt --quiet
  if errorlevel 1 goto :pipfail
) else (
  echo [3/4] Libraries already installed.
)

rem ---------- 4. run pipeline + open dashboard ----------
echo [4/4] Running analysis pipeline ...
echo.
"%VPY%" src\run_all.py
if errorlevel 1 (
  echo.
  echo [!] Pipeline reported an error - see messages above.
  pause
  exit /b 1
)
echo.
echo Done. Dashboard opened in your browser:  web\index.html
echo Reports : output\UC1  output\UC5  output\UC6   ^|  Mapping : docs\UseCase_Layer_Attribute_Mapping.xlsx
pause
exit /b 0

:venvfail
echo [!] Could not create the virtual environment. Opening pre-computed dashboard instead.
start "" "%~dp0web\index.html"
pause
exit /b 1

:pipfail
echo [!] Library installation failed ^(no internet / proxy?^).
echo     Opening the PRE-COMPUTED dashboard that ships with this package.
echo     For a proxy, run:  .venv\Scripts\python -m pip install -r requirements.txt --proxy http://user:pass@host:port
start "" "%~dp0web\index.html"
pause
exit /b 1
