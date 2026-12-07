@echo off
REM Run on a PC WITH internet and the SAME Python version as the offline PC.
REM Creates the folder "wheels"; copy the whole folder (with "wheels") to the offline PC and run run.bat.
cd /d "%~dp0"
set "PY=py -3"
if defined DL_PYTHON set "PY="%DL_PYTHON%""
%PY% -m pip download -r requirements.txt -d wheels --only-binary=:all: --platform win_amd64
echo.
echo Done - folder "wheels" is ready.
pause
