@echo off
chcp 65001 >nul
cd /d "%~dp0"
set RBA_DATA_MODE=local
set PYTHONPATH=%~dp0

if exist "%~dp0.venv\Scripts\python.exe" (
  set "PY=%~dp0.venv\Scripts\python.exe"
) else (
  echo [错误] 未找到虚拟环境 .venv
  echo 请先在本目录执行：
  echo   python -m venv .venv
  echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
  pause
  exit /b 1
)

echo Starting LOCAL mode (for your private Excel imports)...
echo Real data stays on this PC under data\processed\local\
echo System will NOT auto-import data\source_copy\
"%PY%" -m streamlit run restaurant_analytics\app.py
if errorlevel 1 (
  echo.
  echo [错误] 启动失败。若提示 No module named streamlit，请执行：
  echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
)
pause
