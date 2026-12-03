@echo off
REM =====================================================
REM  AI 智能旅游规划师 - Windows 启动脚本（简洁版）
REM =====================================================

echo.
echo [1/3] 检查依赖...
python -c "import streamlit" 2>nul
if errorlevel 1 (
    echo    - 正在安装 streamlit...
    pip install streamlit -q
)

echo.
echo [2/3] 构建知识库...
python "%~dp0src\build_knowledge.py"

echo.
echo [3/3] 启动应用...
echo     浏览器将自动打开 http://localhost:8501
echo.
echo 提示: 如需启用 AI 智能生成, 请先运行:
echo   set DASHSCOPE_API_KEY=your-api-key
echo.

cd /d "%~dp0"
streamlit run app.py --server.port=8501
