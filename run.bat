@echo off
REM 启动脚本 - Windows
chcp 65001 >nul
echo ====================================
echo   🗺️  AI 智能旅游规划师 - 基础档
echo ====================================
echo.

REM 检查 Python
where python >nul 2>&1
if errorlevel 1 (
    echo ❌ 请先安装 Python 3.8+
    pause
    exit /b 1
)

REM 安装依赖
echo 📦 正在安装依赖...
pip install -r requirements.txt -q
if errorlevel 1 (
    echo ⚠️  pip安装可能较慢，如失败请尝试使用国内镜像
    echo    pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
)

REM 构建知识库
echo.
echo 📚 正在构建知识库...
python src\build_knowledge.py

REM 检查 API Key
echo.
if "%DASHSCOPE_API_KEY%"=="" (
    echo ⚠️  未检测到 DASHSCOPE_API_KEY，将使用规则生成模式
    echo    设置 API Key 可启用 AI 智能规划：
    echo    set DASHSCOPE_API_KEY=your-api-key
) else (
    echo ✅ 已配置 DashScope API Key
)

REM 启动应用
echo.
echo 🚀 启动 Streamlit 应用...
echo 💡 浏览器将自动打开 http://localhost:8501
echo.

streamlit run app.py --server.port=8501

pause
