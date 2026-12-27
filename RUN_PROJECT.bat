@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt
if errorlevel 1 python -m pip install -r requirements.txt
python IPL_Cricket_Analysis.py
pause
