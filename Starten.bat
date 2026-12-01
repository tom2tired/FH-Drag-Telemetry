@echo off
cd /d "%~dp0"
python fh_drag_overlay.py %*
if errorlevel 1 pause
