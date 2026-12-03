"""全局配置"""
import os

# 项目根目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 数据目录
DATA_DIR = os.path.join(BASE_DIR, "data")
KNOWLEDGE_DIR = os.path.join(DATA_DIR, "knowledge")
DB_DIR = os.path.join(DATA_DIR, "db")
CHROMA_DIR = os.path.join(DATA_DIR, "chroma_db")

# 确保目录存在
for d in [DATA_DIR, KNOWLEDGE_DIR, DB_DIR, CHROMA_DIR]:
    os.makedirs(d, exist_ok=True)

# DashScope API 配置
# 请在环境变量中设置 DASHSCOPE_API_KEY，或在此处替换
API_KEY = os.environ.get("DASHSCOPE_API_KEY", "sk-your-api-key-here")

# LLM 模型配置
LLM_MODEL = "qwen-plus"
EMBEDDING_MODEL = "text-embedding-v3"

# SQLite 数据库路径
SQLITE_DB = os.path.join(DB_DIR, "travel_planner.db")

# RAG 检索配置
TOP_K = 5
SCORE_THRESHOLD = 0.3

# 城市列表（与知识库对应）
SUPPORTED_CITIES = [
    "武汉", "北京", "上海", "西安", "成都",
    "杭州", "重庆", "厦门", "桂林", "苏州",
    "三亚", "大理"
]

# 城市坐标（用于天气查询和地图定位）
CITY_COORDS = {
    "北京": [39.9042, 116.4074], "上海": [31.2304, 121.4737], "武汉": [30.5928, 114.3055],
    "西安": [34.3416, 108.9398], "成都": [30.5728, 104.0668], "杭州": [30.2741, 120.1551],
    "重庆": [29.5630, 106.5516], "厦门": [24.4798, 118.0894], "桂林": [25.2736, 110.2901],
    "苏州": [31.2990, 120.5853], "三亚": [18.2528, 109.5119], "大理": [25.6065, 100.2676]
}

# 高德地图API配置
AMAP_API_KEY = os.environ.get("AMAP_API_KEY", "")
