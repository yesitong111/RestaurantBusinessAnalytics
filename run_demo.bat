@echo off
chcp 65001 >nul
cd /d "%~dp0"
set RBA_DATA_MODE=demo
set PYTHONPATH=%~dp0
echo Starting DEMO mode (desensitized data only)...
echo Do NOT treat numbers as real business results.
python -m streamlit run restaurant_analytics\app.py
pause
