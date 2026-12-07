@echo off
REM ======================================================================
REM  Delhi CUO - National Spatial Grid Use Cases - one-click start on Windows
REM  (company PC friendly, same approach as the Pushkaralu / Nashik twins)
REM
REM  * Everything goes into a private virtual environment (.venv in this folder).
REM    Nothing is installed system-wide, no admin rights are needed.
REM  * Node.js is NOT needed. Needs Python 3.10 - 3.13 (64-bit) ("Install for me only" needs no admin).
REM  * First run downloads ~60 MB of packages (numpy, pandas, shapely, openpyxl); later runs work offline.
REM  * Offline PC: put the wheel files in a folder "wheels" next to this file
REM    (see README, "Offline install") and run this file - pip then uses only that folder.
REM  * run.bat           -> re-runs the analysis, then opens the dashboard
REM    run.bat view      -> only opens the dashboard (last results, no re-analysis)
REM ======================================================================
setlocal EnableExtensions
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

REM ---- find Python: DL_PYTHON, a Python313 / Python312 / Python311 / Python310 folder next to or inside this folder, "py", then "python"
set "PY="
if defined DL_PYTHON if exist "%DL_PYTHON%" set "PY="%DL_PYTHON%""
for %%V in (313 312 311 310) do (
  if not defined PY if exist "%~dp0..\Python%%V\python.exe" set "PY="%~dp0..\Python%%V\python.exe""
  if not defined PY if exist "%~dp0Python%%V\python.exe" set "PY="%~dp0Python%%V\python.exe""
)
if defined PY goto :checkpy
for %%V in (3.13 3.12 3.11 3.10) do (
  if not defined PY (py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V")
)
if not defined PY (
  where python >nul 2>&1 && set "PY=python"
)
if not defined PY goto :nopy

:checkpy
%PY% -c "import sys; sys.exit(0 if (3, 10) <= sys.version_info[:2] <= (3, 13) else 1)" >nul 2>&1 || goto :nopy
echo == Using Python: %PY%
for /f "delims=" %%v in ('%PY% -c "import sys; print(sys.version.split()[0])"') do echo    version %%v

REM ---- private virtual environment (no Activate.ps1 needed: we call .venv\Scripts\python directly)
if not exist ".venv\Scripts\python.exe" (
  echo == Creating the virtual environment .venv  ^(first run only^)
  %PY% -m venv .venv || goto :err
)
set "VPY=.venv\Scripts\python.exe"

REM ---- packages: only when requirements changed since the last successful install
fc /b requirements.txt .venv\dl_requirements.txt >nul 2>&1
if not errorlevel 1 goto :pkgok
echo == Installing Python packages into .venv  ^(first run: 1-3 minutes^)
if exist "wheels\*.whl" (
  echo    using the local folder "wheels" ^(offline install^)
  "%VPY%" -m pip install --no-index --find-links wheels -r requirements.txt || goto :piperr
) else (
  "%VPY%" -m pip install --upgrade pip >nul 2>&1
  "%VPY%" -m pip install -r requirements.txt || goto :piperr
)
copy /y requirements.txt .venv\dl_requirements.txt >nul
:pkgok

REM ---- analysis pipeline (skipped with "run.bat view")
if /i "%~1"=="view" goto :serve
echo.
echo == Running the analysis: mapping Excel, 500 m grid, simulated layers, UC1 / UC5 / UC6  ^(about 1 minute^)
"%VPY%" src\run_all.py --no-browser || goto :err

:serve
REM ---- an older copy still running would keep the port and show the OLD results
set "PORT=8050"
:portcheck
netstat -ano | findstr /R /C:":%PORT% .*LISTENING" >nul
if errorlevel 1 goto :portfree
echo.
echo  !! Port %PORT% is already in use - most likely an OLDER dashboard window is still running.
echo     Close that black window ^(or press Ctrl+C in it^) so you do not look at the old results.
set /a PORT+=1
if %PORT% LSS 8060 goto :portcheck
:portfree

echo.
echo == Results : output\UC1  output\UC5  output\UC6   ^|  Mapping : docs\UseCase_Layer_Attribute_Mapping.xlsx
"%VPY%" src\serve.py %PORT%
goto :eof

:nopy
echo.
echo Python 3.10, 3.11, 3.12 or 3.13 was not found.
echo  * Install it from https://www.python.org/downloads/  - choose "Install for me only" ^(no admin^)
echo    and tick "Add python.exe to PATH"; or use your company software portal / Microsoft Store;
echo  * or copy a Python installation folder as Python313 next to this file ^(e.g. from a colleague^);
echo  * or set DL_PYTHON=C:\path\to\python.exe in this window and run run.bat again.
echo Meanwhile the PRE-COMPUTED results can be seen with OPEN_DASHBOARD.bat ^(no Python needed^).
goto :err

:piperr
echo.
echo Package download failed. On a company network you usually need the proxy, in this window:
echo    set HTTPS_PROXY=http://your-proxy:8080
echo    set HTTP_PROXY=http://your-proxy:8080
echo and run run.bat again. SSL / certificate errors: ask IT for the pip index or certificate, e.g.
echo    .venv\Scripts\python -m pip config set global.cert C:\path\to\company-ca.pem
echo No internet at all: use the offline "wheels" folder ^(README, "Offline install"^).
echo Meanwhile the PRE-COMPUTED results can be seen with OPEN_DASHBOARD.bat.
:err
echo.
echo Setup failed - see the message above.
pause
exit /b 1
