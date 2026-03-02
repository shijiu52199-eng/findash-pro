@echo off
chcp 65001 >nul
echo.
echo ========================================
echo   月度业绩表处理系统 - 快速部署脚本
echo ========================================
echo.

REM 检查 Python 是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

echo [1/6] 检测到 Python
python --version

REM 检查 pip 是否可用
pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] pip 不可用
    pause
    exit /b 1
)

echo [2/6] pip 可用

REM 安装依赖
echo [3/6] 正在安装依赖包...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [错误] 依赖安装失败
    pause
    exit /b 1
)

echo [4/6] 依赖安装完成

REM 创建必要目录
echo [5/6] 创建必要目录...
if not exist "temp_uploads" mkdir temp_uploads
if not exist "模板库" mkdir 模板库

echo [6/6] 目录创建完成

echo.
echo ========================================
echo   准备工作已完成！
echo ========================================
echo.
echo 下一步操作：
echo.
echo 1. 将代码推送到 GitHub：
echo    git init
echo    git add .
echo    git commit -m "Initial commit"
echo    git remote add origin https://github.com/你的用户名/你的仓库名.git
echo    git push -u origin main
echo.
echo 2. 访问 Streamlit Cloud 部署：
echo    https://share.streamlit.io
echo.
echo 3. 或者直接在本地运行测试：
echo    streamlit run
echo.
echo ========================================
echo.
pause
