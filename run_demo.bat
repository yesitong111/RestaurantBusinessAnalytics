@echo off
chcp 65001 >nul
cd /d "%~dp0"
set RBA_DATA_MODE=demo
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

echo [1/2] 准备脱敏测试台账并预装演示数据库...
"%PY%" scripts\generate_demo_data.py
if errorlevel 1 (
  echo 生成测试台账失败
  pause
  exit /b 1
)
"%PY%" scripts\prepare_demo_db.py
if errorlevel 1 (
  echo 预装演示数据失败
  pause
  exit /b 1
)

echo [2/2] Starting DEMO mode...
echo 打开后各分析模块应已有数据，无需手动上传。
echo 金额为脱敏估算，不代表真实经营结果。
"%PY%" -m streamlit run restaurant_analytics\app.py
if errorlevel 1 (
  echo.
  echo [错误] 启动失败。若提示 No module named streamlit，请执行：
  echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
)
pause
