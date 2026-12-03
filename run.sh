#!/bin/bash
# 启动脚本 - Linux/Mac
echo "🗺️ AI 智能旅游规划师 - 基础档"
echo "===================================="

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 请先安装 Python 3.8+"
    exit 1
fi

# 安装依赖
echo "📦 正在安装依赖..."
pip3 install -r requirements.txt -q

# 构建知识库
echo "📚 正在构建知识库..."
python3 src/build_knowledge.py

# 启动应用
echo ""
echo "🚀 启动 Streamlit 应用..."
echo "💡 浏览器将自动打开 http://localhost:8501"
echo ""

# 可选：配置 DashScope API Key
if [ -z "$DASHSCOPE_API_KEY" ]; then
    echo "⚠️  未检测到 DASHSCOPE_API_KEY，将使用规则生成模式"
    echo "   设置 API Key 可启用 AI 智能规划："
    echo "   export DASHSCOPE_API_KEY=your-api-key"
fi

streamlit run app.py --server.port=8501
