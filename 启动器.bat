@echo off
chcp 65001 >nul
title FinDash Pro 智能财务仪表盘 v2.3 启动器
color 0A

set APP_FILE=app.py
set DEFAULT_PORT=9502

cd /d %~dp0
echo ==============================================
echo    FinDash Pro v2.3 智能财务仪表盘 启动器
echo ==============================================
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ 未检测到Python环境，请先安装Python 3.8+
    pause
    exit
)

echo [2/4] 检查依赖...
python -c "import streamlit, pandas, plotly, openpyxl, pyarrow" >nul 2>&1
if %errorlevel% neq 0 (
    echo ⚠️ 正在自动安装依赖...
    pip install -r requirements.txt
)

echo [3/4] 启动服务...
echo 服务地址：http://localhost:%DEFAULT_PORT%
echo 启动完成后会自动打开浏览器
echo.

streamlit run %APP_FILE% --server.port %DEFAULT_PORT% --server.address 127.0.0.1

if %errorlevel% neq 0 (
    echo ❌ 服务启动失败
    pause
)