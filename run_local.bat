@echo off
chcp 65001 >nul
cd /d "%~dp0"
set RBA_DATA_MODE=local
set PYTHONPATH=%~dp0
echo Starting LOCAL mode (for your private Excel imports)...
echo Real data stays on this PC under data\processed\local\
echo System will NOT auto-import data\source_copy\
python -m streamlit run restaurant_analytics\app.py
pause
