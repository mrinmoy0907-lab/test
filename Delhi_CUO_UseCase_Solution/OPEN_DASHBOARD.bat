@echo off
REM Opens the last computed results directly from disk (no Python, no server needed).
REM With Python set up, "run.bat view" serves the same dashboard on http://localhost:8050
start "" "%~dp0web\index.html"
