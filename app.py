"""
AI 智能旅游规划师 - 主应用
功能：
1. 📝 行程生成 - 输入目的地和天数，自动生成行程
2. 📅 行程时间轴 - 以时间轴形式展示每日行程
3. 🎴 景点卡片 - 卡片形式展示景点信息
4. 💬 知识库问答 - 基于景点知识库回答问题
5. 📜 历史记录 - 查看已保存的行程
"""
# ========================================================
# 1. 文件最顶部的导入模块
# ========================================================
import os
import sys
import json
import time
import base64  # 新增：用于处理本地图片
import textwrap  # 新增：用于去除多行 HTML 的缩进
import pandas as pd  # <-- 新增这行，用于地图数据处理
import urllib.request  # <-- 新增这行，用于请求免费天气 API
import datetime

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import streamlit as st

# ========================================================
# 2. 新增：将 DEFAULT_ONLINE_IMAGES 直接定义在这里（全局最顶部最安全！）
# ========================================================
DEFAULT_ONLINE_IMAGES = {
    "历史古迹": "https://images.unsplash.com/photo-1599661046289-e31897846e41?w=800&q=80",
    "自然景观": "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80",
    "人文景观": "https://images.unsplash.com/photo-1548919973-5cef591cdbc9?w=800&q=80",
    "皇家园林": "https://images.unsplash.com/photo-1528164344705-47542687000d?w=800&q=80",
    "文化街区": "https://images.unsplash.com/photo-1555396273-367ea4eb4db5?w=800&q=80",
    "美食街区": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=800&q=80",
    "博物馆": "https://images.unsplash.com/photo-1566127444979-b3d2b654e3d7?w=800&q=80",
    "商业街区": "https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=800&q=80",
    "休闲娱乐": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800&q=80",
    "现代建筑": "https://images.unsplash.com/photo-1486325212027-8081e485255e?w=800&q=80",
    "古典园林": "https://images.unsplash.com/photo-1528164344705-47542687000d?w=800&q=80",
    "主题乐园": "https://images.unsplash.com/photo-1513889961551-628c1e5e2ee9?w=800&q=80",
    "特色交通": "https://images.unsplash.com/photo-1474487548417-781cb71495f3?w=800&q=80",
    "特色景观": "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800&q=80",
}

# 12个城市的中心坐标（用于天气和地图未匹配时的兜底）
CITY_COORDS = {
    "北京": [39.9042, 116.4074], "上海": [31.2304, 121.4737], "武汉": [30.5928, 114.3055],
    "西安": [34.3416, 108.9398], "成都": [30.5728, 104.0668], "杭州": [30.2741, 120.1551],
    "重庆": [29.5630, 106.5516], "厦门": [24.4798, 118.0894], "桂林": [25.2736, 110.2901],
    "苏州": [31.2990, 120.5853], "三亚": [18.2528, 109.5119], "大理": [25.6065, 100.2676]
}

# 高德地图API密钥
AMAP_API_KEY = os.environ.get("AMAP_API_KEY", "")

# 核心景点的具体经纬度（用于在 st.map 上精准打点）
ATTRACTION_COORDS = {
    "黄鹤楼": {"lat": 30.5446, "lon": 114.3015}, "东湖风景区": {"lat": 30.5606, "lon": 114.3789},
    "东湖风景区（听涛+磨山景区）": {"lat": 30.5606, "lon": 114.3789}, "武汉大学": {"lat": 30.5379, "lon": 114.3642},
    "长江大桥": {"lat": 30.5501, "lon": 114.2885}, "户部巷": {"lat": 30.5471, "lon": 114.3021},
    "湖北省博物馆": {"lat": 30.5619, "lon": 114.3592}, "江汉路步行街": {"lat": 30.5847, "lon": 114.2905},
    "汉口江滩": {"lat": 30.5912, "lon": 114.3091}, "磨山楚文化园": {"lat": 30.5482, "lon": 114.4121},
    "故宫博物院": {"lat": 39.9163, "lon": 116.3972}, "长城（八达岭/慕田峪）": {"lat": 40.3591, "lon": 116.5627},
    "天安门广场": {"lat": 39.9055, "lon": 116.3976}, "颐和园": {"lat": 40.0001, "lon": 116.2755},
    "天坛公园": {"lat": 39.8822, "lon": 116.4118}, "北海公园": {"lat": 39.9248, "lon": 116.3892},
    "什刹海（南锣鼓巷）": {"lat": 39.9377, "lon": 116.4028}, "798艺术区": {"lat": 39.9821, "lon": 116.4921},
    "外滩": {"lat": 31.2407, "lon": 121.4903}, "东方明珠": {"lat": 31.2397, "lon": 121.4997},
    "东方明珠塔": {"lat": 31.2397, "lon": 121.4997}, "豫园（城隍庙）": {"lat": 31.2272, "lon": 121.4921},
    "豫园": {"lat": 31.2272, "lon": 121.4921}, "上海迪士尼乐园": {"lat": 31.1413, "lon": 121.6631},
    "南京路步行街": {"lat": 31.2347, "lon": 121.4746}, "田子坊": {"lat": 31.2071, "lon": 121.4687},
    "上海博物馆": {"lat": 31.2289, "lon": 121.4751}
}

# 精心策划的12座城市住宿推荐
HOTEL_RECOMMENDATIONS = {
    "武汉": ["汉口江滩奢华江景酒店（下楼即江汉路步行街）", "昙华林文艺特色民宿（临近黄鹤楼景区）",
             "东湖绿道湖畔度假村（樱花季绝佳赏樱落脚点）"],
    "北京": ["前门传统老北京四合院（步行可看天安门升旗）", "王府井潮流星级酒店（市中心、交通网络发达）",
             "颐和园皇家园林中式会所（清幽雅致、避开尘嚣）"],
    "上海": ["外滩万国建筑群江景酒店（魔都夜景天际线尽收眼底）", "静安寺海派复古洋房民宿（优雅小资、美食如云）",
             "迪士尼乐园亲子度假酒店（主题乐园班车接送）"],
    "西安": ["钟鼓楼关中风情美宿（美食街区环绕、出行极便利）", "大唐不夜城大唐风雅酒店（沉浸式盛唐夜景体验）",
             "华清池温泉度假酒店（游玩兵马俑后的完美解乏处）"],
    "成都": ["春熙路太古里潮流酒店（购物天堂、年轻时尚首选）", "宽窄巷子传统川西四合院（静谧古朴、体验盖碗茶）",
             "熊猫基地竹林风情亲子酒店（看大熊猫快人一步）"],
    "杭州": ["西湖断桥中式湖景客栈（依山傍水、西湖十景推窗即见）", "灵隐寺静心禅意精舍（清幽深山古寺旁、洗涤心灵）",
             "西溪湿地避世摇橹度假村（隐匿于密布水网与芦苇间）"],
    "重庆": ["洪崖洞悬崖高空江景酒店（推窗看金色千与千寻夜景）", "解放碑十字路口奢华酒店（核心商圈、立体轻轨直达）",
             "磁器口古镇巴渝民俗客栈（青石板路旁、古色古香）"],
    "厦门": ["鼓浪屿万国洋房民宿（静谧海岛风情、听海浪入眠）", "环岛路椰林海景星级酒店（出门即白色沙滩、海风拂面）",
             "曾厝垵文艺青年客栈（超高性价比、小清新打卡圣地）"],
    "桂林": ["漓江畔山水极简美宿（群山环抱、江水倒影如画）", "阳朔西街异国风情客栈（下楼即啤酒鱼美食街、夜生活丰富）",
             "龙脊梯田苗寨吊脚楼（看云雾缭绕与层层金浪）"],
    "苏州": ["平江路枕河人家客栈（推窗听评弹、感受江南烟雨）", "拙政园苏式古典私家园林酒店（古典雅致、静谧悠然）",
             "金鸡湖畔现代摩天大楼酒店（俯瞰苏州中心现代繁华）"],
    "三亚": ["亚龙湾私家沙滩高端度假酒店（享受水清沙白和椰林树影）", "海棠区免税城旁度假酒店（便利购物与一线蔚蓝海水）",
             "大东海高性价比海景客栈（离市区近、下楼品尝海鲜夜市）"],
    "大理": ["双廊洱海无敌海景客栈（面朝大海、网红旅拍绝佳地）", "大理古城白族特色民居（感受慢生活、夜晚人民路听歌）",
             "苍山洗马潭下避世度假酒店（云海缭绕、环境极其清幽）"]
}

# ========================================================
# 3. 页面配置
# ========================================================
st.set_page_config(
    page_title="AI 智能旅游规划师",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def get_image_base64(path):
    """将本地图片路径转换为 Base64 编码，解决浏览器无法直接加载本地磁盘绝对路径的问题"""
    if path and os.path.isfile(path):
        try:
            with open(path, "rb") as f:
                data = f.read()
            encoded = base64.b64encode(data).decode()
            mime = "image/jpeg"
            if path.lower().endswith(".png"):
                mime = "image/png"
            elif path.lower().endswith(".gif"):
                mime = "image/gif"
            return f"data:{mime};base64,{encoded}"
        except Exception:
            return ""
    return ""


def get_weather(city_name: str, start_date, end_date) -> str:
    """使用 Open-Meteo 免费获取指定城市在指定日期范围内的真实天气预测"""
    import json
    import urllib.request
    import ssl  # 新增：引入 SSL 模块，用于解决本地 Python 的 SSL 证书拦截问题

    center = CITY_COORDS.get(city_name, [30.5928, 114.3055])
    s_str = start_date.strftime("%Y-%m-%d")
    e_str = end_date.strftime("%Y-%m-%d")

    # 兼容最新版 API，将 weathercode 升级为 weather_code 进行查询
    url = f"https://api.open-meteo.com/v1/forecast?latitude={center[0]}&longitude={center[1]}&daily=weather_code,temperature_2m_max,temperature_2m_min&timezone=Asia%2FShanghai&start_date={s_str}&end_date={e_str}"

    try:
        # 核心修复：创建未经验证的 SSL 上下文，彻底绕过国内本地环境加载 HTTPS 证书失败的 Bug
        context = ssl._create_unverified_context()
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})

        # 适当放宽连接超时限制至 5 秒，给慢网环境充足的缓冲时间
        with urllib.request.urlopen(req, context=context, timeout=5) as response:
            data = json.loads(response.read().decode())

        daily = data.get("daily", {})
        times = daily.get("time", [])
        # 兼容新、旧版 API 字段命名
        codes = daily.get("weather_code", daily.get("weathercode", []))
        t_max = daily.get("temperature_2m_max", [])
        t_min = daily.get("temperature_2m_min", [])

        weather_desc = {
            0: "☀️ 晴朗", 1: "🌤️ 晴到多云", 2: "⛅ 多云", 3: "☁️ 阴天",
            45: "🌫️ 有雾", 48: "🌫️ 霾", 51: "🌧️ 细雨", 53: "🌧️ 小雨",
            55: "🌧️ 密集细雨", 61: "🌧️ 小雨", 63: "🌧️ 中雨", 65: "🌧️ 大雨",
            71: "❄️ 小雪", 73: "❄️ 中雪", 75: "❄️ 大雪", 80: "🌦️ 阵雨",
            81: "🌦️ 中等阵雨", 82: "⛈️ 强阵雨", 95: "⛈️ 雷阵雨"
        }

        weather_parts = []
        for i in range(min(len(times), len(codes))):
            date_str = times[i]
            desc = weather_desc.get(codes[i], "🌤️ 晴好")
            weather_parts.append(f"({date_str[5:]}) {desc} {t_min[i]}°C～{t_max[i]}°C")

        if weather_parts:
            return " | ".join(weather_parts)
        else:
            return f"未能获取日期区间（{s_str} 至 {e_str}）内的真实天气数据。"

    except Exception as e:
        # 发生异常时直接呈现具体底层原因（如 Network Timeout 或 Connection Refused），不作人工合成模拟
        return f"⚠️ 真实天气 API 获取失败（原因: {str(e)}）。请检查网络状态或稍后再试。"


def clean_html(html_str):
    """
    清洗 HTML 字符串：
    1. 移除所有空行
    2. 清除每行行首和行尾的所有空格缩进（归零）
    这样可以 100% 避免 Markdown 解析器将带缩进的 HTML 误判为代码块
    """
    return "\n".join(line.strip() for line in html_str.split("\n") if line.strip())


def render_day_map(city: str, attractions: list):
    """进阶功能核心：高德中文地图路线展示 (DivIcon序号常驻标签 + 蓝色虚线连线)"""
    coords_list = []
    for a_idx, att in enumerate(attractions):
        name = att.get("name", "")
        lat_lon = None
        for k, v in ATTRACTION_COORDS.items():
            if k in name or name in k:
                lat_lon = v
                break
        if lat_lon:
            coords_list.append({"name": name, "latitude": lat_lon["lat"], "longitude": lat_lon["lon"]})
        else:
            import random
            center = CITY_COORDS.get(city, [30.5928, 114.3055])
            coords_list.append({
                "name": name,
                "latitude": center[0] + random.uniform(-0.015, 0.015),
                "longitude": center[1] + random.uniform(-0.015, 0.015)
            })
    if coords_list:
        df = pd.DataFrame(coords_list)
        st.caption("🗺️ **今日游览景点在高德地图上的分布与连线：**")
        try:
            import folium
            from streamlit_folium import st_folium

            # 1. 使用高德简约微调底图 (style=8)
            m = folium.Map(
                location=[df["latitude"].mean(), df["longitude"].mean()],
                zoom_start=12,
                tiles='https://wprd02.is.autonavi.com/appmaptile?x={x}&y={y}&z={z}&lang=zh_cn&size=1&scl=1&style=8',
                attr='AutoNavi'
            )
            points = []
            for idx, row in df.iterrows():
                loc = [row["latitude"], row["longitude"]]
                points.append(loc)

                # 2. 构建精美的常驻 HTML 景点标签（左侧圆形序号 + 右侧常显白底地名）
                html_pin = f"""
                <div style="display: flex; align-items: center; white-space: nowrap;">
                    <div style="background-color:#2563eb;color:white;border-radius:50%;width:24px;height:24px;display:flex;justify-content:center;align-items:center;font-weight:bold;border:2px solid white;box-shadow:0 2px 5px rgba(0,0,0,0.25);font-size:11px;flex-shrink:0;">
                        {idx + 1}
                    </div>
                    <div style="background-color:rgba(255,255,255,0.95);color:#1e3a8a;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:bold;margin-left:5px;border:1px solid #bfdbfe;box-shadow:0 2px 4px rgba(0,0,0,0.1);">
                        {row['name']}
                    </div>
                </div>
                """
                folium.Marker(
                    location=loc,
                    icon=folium.DivIcon(html=html_pin, icon_size=(180, 30), icon_anchor=(12, 12))
                ).add_to(m)

            # 3. 绘制蓝色交通规划连线
            if len(points) > 1:
                folium.PolyLine(locations=points, color="#2563eb", weight=3.5, opacity=0.85, dash_array="6, 6").add_to(
                    m)

            st_folium(m, width=800, height=350, returned_objects=[])
        except ImportError:
            st.map(df, latitude="latitude", longitude="longitude", size=20)
            st.caption(
                "💡 *提示：在 Terminal 运行 `pip install folium streamlit-folium` 并重启，即可加载高清中文高德连线地图！*")


# 自定义 CSS —— 蓝色系统一主题
st.markdown("""
<style>
    /* ====== 主题色变量（统一蓝灰配色） ====== */
    :root {
        --primary: #1e40af;        /* 深蓝（主色） */
        --primary-medium: #2563eb; /* 中蓝 */
        --primary-light: #3b82f6;  /* 亮蓝（时间轴/强调） */
        --bg-blue: #eff6ff;        /* 浅蓝背景（提示框） */
        --bg-soft: #f1f5f9;        /* 蓝灰背景（轻量内容） */
        --bg-card: #f8fafc;        /* 极浅蓝灰（卡片次级背景） */
        --border: #dbeafe;         /* 蓝色边框 */
        --border-soft: #e2e8f0;    /* 浅灰蓝边框 */
        --text-main: #1e3a8a;      /* 主文字色（深蓝） */
        --text-muted: #64748b;     /* 次级文字（蓝灰） */
        --text-soft: #94a3b8;      /* 弱化文字 */
        --accent: #0284c7;         /* 天蓝（评分/强调） */
        --shadow: rgba(30, 64, 175, 0.08);
        --shadow-hover: rgba(30, 64, 175, 0.18);
    }

    /* ====== 标题与通用 ====== */
    .main-title { font-size: 2.5rem; font-weight: 700; text-align: center;
        margin-bottom: 0.5rem; color: var(--primary); letter-spacing: -0.02rem; }
    .subtitle { text-align: center; color: var(--text-muted); margin-bottom: 2rem;
        font-size: 1.05rem; }
    .section-title { font-size: 1.5rem; font-weight: 700; margin: 1.5rem 0 1rem 0;
        color: var(--primary); border-bottom: 2px solid var(--border); padding-bottom: 0.5rem; }
    .sub-title { font-size: 1.2rem; font-weight: 600; color: var(--primary-medium);
        margin: 1rem 0 0.75rem 0; }

    /* ====== 标签类（统一浅蓝底+深蓝字） ====== */
    .city-tag { display: inline-block; padding: 4px 12px; background: var(--bg-blue);
        border-radius: 16px; margin: 3px; font-size: 0.85rem; color: var(--primary-medium);
        border: 1px solid var(--border); font-weight: 500; transition: all 0.2s; }
    .city-tag:hover { background: var(--border); transform: translateY(-1px); }
    .time-chip { display: inline-block; background: var(--bg-blue); color: var(--primary);
        padding: 3px 10px; border-radius: 10px; font-size: 0.8rem; margin-right: 8px;
        font-weight: 500; border: 1px solid var(--border); }
    .badge { display: inline-block; background: var(--bg-soft); color: var(--text-main);
        padding: 2px 10px; border-radius: 10px; font-size: 0.8rem;
        border: 1px solid var(--border-soft); margin: 0 4px; font-weight: 500; }
    .rating { color: var(--primary); font-weight: 600; }
    .price-tag { display: inline-block; background: var(--bg-blue); color: var(--primary-medium);
        padding: 3px 10px; border-radius: 10px; font-size: 0.8rem; border: 1px solid var(--border);
        font-weight: 500; }

    /* ====== 卡片容器（统一白底+淡蓝边） ====== */
    .card { background: white; border-radius: 12px; padding: 1.2rem;
        box-shadow: 0 2px 10px var(--shadow); transition: all 0.25s;
        border: 1px solid var(--border-soft); }
    .card:hover { transform: translateY(-3px); box-shadow: 0 6px 20px var(--shadow-hover);
        border-color: var(--border); }
    .attraction-card { background: white; border-radius: 12px; padding: 1.2rem;
        box-shadow: 0 2px 10px var(--shadow); transition: all 0.25s;
        border: 1px solid var(--border-soft); }
    .attraction-card:hover { transform: translateY(-3px); box-shadow: 0 6px 20px var(--shadow-hover);
        border-color: var(--border); }

    /* ====== 时间轴 ====== */
    .timeline-item { border-left: 3px solid var(--primary-light); padding: 1rem 0 1rem 1.5rem;
        margin-left: 1rem; position: relative; }
    .timeline-item::before { content: ''; position: absolute; left: -0.55rem; top: 1.3rem;
        width: 14px; height: 14px; background: var(--primary); border-radius: 50%;
        border: 3px solid white; box-shadow: 0 0 0 1px var(--primary-light); }

    /* ====== 语义提示框（全部改用蓝/蓝灰） ====== */
    .tip-box { background: var(--bg-blue); padding: 0.8rem 1rem; border-radius: 10px;
        border-left: 3px solid var(--primary-light); margin: 0.5rem 0; color: var(--text-main); }
    .info-box { background: var(--bg-blue); padding: 0.8rem 1rem; border-radius: 10px;
        border-left: 3px solid var(--primary-medium); margin: 0.5rem 0; color: var(--text-main); }  /* <-- 增加了 color 属性 */
    .soft-box { background: var(--bg-soft); padding: 0.8rem 1rem; border-radius: 10px;
        border-left: 3px solid var(--border); margin: 0.5rem 0; color: var(--text-muted); }  /* <-- 增加了 color 属性 */
    .card-sub { background: var(--bg-card); padding: 0.6rem 0.8rem; border-radius: 8px;
        margin-top: 0.4rem; font-size: 0.88rem; color: var(--text-muted); }

    /* ====== 亮点栏（蓝色线性渐变） ====== */
    .highlight-box { background: linear-gradient(135deg, var(--bg-blue) 0%, #dbeafe 100%);
        padding: 1rem; border-radius: 10px; border-left: 4px solid var(--primary);
        text-align: center; font-weight: 600; color: var(--primary); transition: all 0.2s; }
    .highlight-box:hover { background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%);
        transform: translateY(-2px); }

    /* ====== 来源标识 ====== */
    .source-llm { background: var(--bg-blue); color: var(--primary); padding: 4px 12px;
        border-radius: 12px; font-size: 0.8rem; font-weight: 600; border: 1px solid var(--border); }
    .source-rule { background: var(--bg-soft); color: var(--text-muted); padding: 4px 12px;
        border-radius: 12px; font-size: 0.8rem; font-weight: 500; border: 1px solid var(--border-soft); }

    /* ====== 辅助文字色 ====== */
    .text-muted { color: var(--text-muted); }
    .text-soft { color: var(--text-soft); }
    .text-main { color: var(--text-main); }
    .text-accent { color: var(--accent); font-weight: 600; }
    .text-primary { color: var(--primary); font-weight: 600; }

    /* ====== Streamlit 组件美化 ====== */
    [data-testid="stMetric"] { background: white; padding: 1.1rem 1.2rem;
        border-radius: 12px; box-shadow: 0 2px 10px var(--shadow);
        border: 1px solid var(--border-soft); transition: all 0.2s; }
    [data-testid="stMetric"]:hover { border-color: var(--border); box-shadow: 0 4px 14px var(--shadow-hover); }
    [data-testid="stMetricLabel"] p { color: var(--text-muted) !important; font-size: 0.85rem; }
    [data-testid="stMetricValue"] { color: var(--primary) !important; font-weight: 700 !important; }

    /* Streamlit 普通按钮（首页卡片）使用浅蓝色 */
    .stButton > button {
        background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%);
        border: 1px solid #bfdbfe; color: #1e40af; padding: 1rem; 
        font-weight: 500; border-radius: 12px; transition: all 0.2s; 
        box-shadow: 0 2px 8px rgba(30, 64, 175, 0.1); font-size: 0.9rem;
        white-space: pre-wrap; line-height: 1.5;
    }
    .stButton > button:hover {
        background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%);
        border-color: #93c5fd; box-shadow: 0 4px 14px rgba(30, 64, 175, 0.15); 
        transform: translateY(-2px);
    }
    .stButton > button:active {
        transform: translateY(0);
    }

    /* Streamlit 主按钮（primary）使用中等蓝色 */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        border: none; color: white; padding: 0.6rem 1.4rem; font-weight: 600;
        transition: all 0.2s; box-shadow: 0 2px 8px rgba(37, 99, 235, 0.3);
    }
    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
        box-shadow: 0 4px 14px rgba(37, 99, 235, 0.4); transform: translateY(-1px);
    }

    /* 侧栏容器内边距 */
    [data-testid="stSidebar"] { background: linear-gradient(180deg, #f8fafc 0%, #eff6ff 100%); }
    [data-testid="stSidebarNav"] li a { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)


# 初始化 (💡 修正：使用新版缓存装饰器 @st.cache_resource 清除黄条废弃警告)
@st.cache_resource(show_spinner=False)
def init_services():
    from rag_engine import init_rag
    from trip_engine import init_planner, init_agent_planner
    from db_store import init_db

    rag = init_rag()
    planner = init_planner(rag_engine=rag)
    agent_planner = init_agent_planner(rag_engine=rag)
    db = init_db()
    return rag, planner, agent_planner, db


# ============ 侧边栏 ============
def render_sidebar():
    with st.sidebar:
        st.markdown("""
        <div style="padding:1rem 0 1.5rem 0;text-align:center">
            <div style="font-size:2rem;margin-bottom:0.3rem">🗺️</div>
            <div style="font-weight:bold;font-size:1.1rem;color:#1e40af">AI 智能旅游规划师</div>
            <div style="font-size:0.85rem;color:#64748b">定制您的专属旅程</div>
        </div>
        """, unsafe_allow_html=True)

        current_page = st.session_state.get('current_page', '首页')
        pages = ["🏠 首页", "✈️ 行程规划", "💬 景点问答", "📚 知识库浏览", "📜 历史记录"]

        page_index = 0
        for i, p in enumerate(pages):
            if current_page in p or p in current_page:
                page_index = i
                break

        selected_page = st.radio(
            "",
            pages,
            index=page_index,
            key="sidebar_page"
        )

        if selected_page != current_page:
            st.session_state['current_page'] = selected_page
            st.rerun()  # 💡 修正：升级为 st.rerun() 防止崩溃

        st.markdown("---")
        st.markdown("### 🏙️ 热门城市")

        try:
            cities = list(init_services()[0].kb.cities.keys())
        except Exception:
            cities = ["武汉", "北京", "上海", "西安", "成都", "杭州",
                      "重庆", "厦门", "桂林", "苏州", "三亚", "大理"]

        city_cols = st.columns(3)
        for i, city in enumerate(cities):
            with city_cols[i % 3]:
                if st.button(f"📍 {city}", key=f"sidebar_city_{city}", help=f"点击跳转到{city}行程规划"):
                    st.session_state['current_page'] = "✈️ 行程规划"
                    st.session_state['quick_city'] = city
                    st.rerun()  # 💡 修正：升级为 st.rerun() 防止崩溃

        st.markdown("---")
        st.markdown("### ⚙️ 系统信息")

        # 检测 API 状态并恢复精美的配置显示框
        from config import API_KEY
        if API_KEY and not API_KEY.startswith("sk-your"):
            st.success("✅ DashScope API 已配置")
            st.caption("模型: qwen-plus + text-embedding-v3")
        else:
            st.warning("⚠️ 未配置 DashScope API")
            st.caption("将使用规则生成 + 关键词检索")
            st.caption("设置: 更改 config.py 中的 API_KEY 变量")

        try:
            stats = init_services()[3].get_stats()
            st.markdown("### 📊 使用统计")
            col1, col2 = st.columns(2)
            with col1:
                st.metric("生成行程", stats["trips_count"])
            with col2:
                st.metric("问答记录", stats["qa_count"])
        except Exception:
            pass

        st.markdown("---")
        st.markdown("""
        <div style="text-align:center;padding:0.5rem">
            <div style="font-size:0.8rem;color:#94a3b8">© 2026 AI 智能旅游规划师</div>
            <div style="font-size:0.7rem;color:#cbd5e1;margin-top:0.2rem">让旅行更简单</div>
        </div>
        """, unsafe_allow_html=True)

    return page_index  # 保证有页面索引返回


# ============ 首页 ============
def render_home():
    st.markdown('<div class="main-title">🗺️ AI 智能旅游规划师</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">输入目的地 and 天数，AI 为你量身定制个性化行程</div>',
                unsafe_allow_html=True)

    st.markdown("### 🎯 核心功能")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if st.button("✈️\n智能行程规划\n\n输入目的地和天数，AI 自动生成合理行程",
                     key="home_trip"):
            st.session_state['current_page'] = "✈️ 行程规划"
            st.rerun()  # 💡 修正：升级为 st.rerun() 防止崩溃
    with col2:
        if st.button("📅\n时间轴展示\n\n清晰展示每日行程安排和时间分配",
                     key="home_timeline"):
            st.session_state['current_page'] = "✈️ 行程规划"
            st.rerun()  # 💡 修正：升级为 st.rerun() 防止崩溃
    with col3:
        if st.button("🎴\n景点卡片\n\n卡片形式展示景点详情、评分、门票等",
                     key="home_cards"):
            st.session_state['current_page'] = "📚 知识库浏览"
            st.rerun()  # 💡 修正：升级为 st.rerun() 防止崩溃
    with col4:
        if st.button("💬\n知识库问答\n\n基于 RAG 检索回答景点相关问题",
                     key="home_qa"):
            st.session_state['current_page'] = "💬 景点问答"
            st.rerun()  # 💡 修正：升级为 st.rerun() 防止崩溃

    st.markdown("---")

    # 快速开始 - 点击城市直接跳转生成行程
    st.markdown("### 🚀 快速开始")
    st.markdown("选择一个热门目的地，立即生成行程：")

    cities_data = {
        "北京": "🏛️ 历史古都 · 故宫长城",
        "上海": "🏙️ 东方明珠 · 摩登都市",
        "武汉": "🌸 樱花之城 · 江城市井",
        "西安": "🏺 十三朝古都 · 兵马俑",
        "成都": "🐼 熊猫故乡 · 美食天堂",
        "杭州": "🌊 人间天堂 · 西湖美景",
        "重庆": "🌃 8D魔幻 · 火锅之城",
        "厦门": "🏖️ 海上花园 · 鼓浪屿",
    }

    cols = st.columns(4)
    for i, (city, desc) in enumerate(cities_data.items()):
        with cols[i % 4]:
            if st.button(f"{city}\n{desc}", key=f"home_city_{city}"):
                st.session_state['current_page'] = "✈️ 行程规划"
                st.session_state['quick_city'] = city
                st.rerun()  # 💡 修正：升级为 st.rerun() 防止崩溃

    st.markdown("---")

    # 使用指南 - 直接展示，不折叠
    st.markdown("### 📖 使用指南")
    guide_cols = st.columns(4)
    with guide_cols[0]:
        st.markdown("""
        <div class="card" style="padding:1rem;text-align:center">
            <div style="font-size:2rem">1️⃣</div>
            <b class="text-primary" style="display:block;margin-top:0.5rem">行程规划</b>
            <p class="text-muted" style="font-size:0.85rem;margin-top:0.3rem">选择目的地和天数，AI 生成专属行程</p>
        </div>
        """, unsafe_allow_html=True)
    with guide_cols[1]:
        st.markdown("""
        <div class="card" style="padding:1rem;text-align:center">
            <div style="font-size:2rem">2️⃣</div>
            <b class="text-primary" style="display:block;margin-top:0.5rem">景点问答</b>
            <p class="text-muted" style="font-size:0.85rem;margin-top:0.3rem">询问任何关于景点的问题</p>
        </div>
        """, unsafe_allow_html=True)
    with guide_cols[2]:
        st.markdown("""
        <div class="card" style="padding:1rem;text-align:center">
            <div style="font-size:2rem">3️⃣</div>
            <b class="text-primary" style="display:block;margin-top:0.5rem">知识库浏览</b>
            <p class="text-muted" style="font-size:0.85rem;margin-top:0.3rem">查看所有城市的景点信息</p>
        </div>
        """, unsafe_allow_html=True)
    with guide_cols[3]:
        st.markdown("""
        <div class="card" style="padding:1rem;text-align:center">
            <div style="font-size:2rem">4️⃣</div>
            <b class="text-primary" style="display:block;margin-top:0.5rem">历史记录</b>
            <p class="text-muted" style="font-size:0.85rem;margin-top:0.3rem">查看之前生成的行程</p>
        </div>
        """, unsafe_allow_html=True)


# ============ 行程规划页面 ============
def render_trip_planner():
    st.markdown("## ✈️ 智能行程规划")
    st.markdown("输入目的地和游玩天数，AI 为你生成专属行程")

    rag, planner, agent_planner, db = init_services()
    cities = list(rag.kb.cities.keys())

    import datetime
    today = datetime.date.today()

    # 快速选择城市（从首页跳转）
    quick_city = st.session_state.get('quick_city')
    if quick_city and quick_city in cities:
        default_city_idx = cities.index(quick_city)
        st.session_state['current_city'] = quick_city
        del st.session_state['quick_city']
    elif 'current_city' in st.session_state and st.session_state['current_city'] in cities:
        default_city_idx = cities.index(st.session_state['current_city'])
    else:
        default_city_idx = 0

    st.markdown("""
    <div style="background:linear-gradient(135deg,#eff6ff 0%,#dbeafe 100%);border-radius:12px;padding:1.2rem;margin-bottom:1rem;border:1px solid #bfdbfe;">
        <div style="font-weight:600;color:#1e40af;margin-bottom:0.5rem;">🎯 自定义行程需求</div>
        <div style="font-size:0.9rem;color:#64748b;margin-bottom:0.3rem;">告诉 AI 您的旅行偏好，让行程更符合您的需求</div>
    </div>
    """, unsafe_allow_html=True)

    user_requirements = st.text_area(
        "💡 输入您的旅行偏好和需求（可选）",
        value=st.session_state.get('user_requirements', ''),
        height=60,
        placeholder="例如：喜欢自然风光、想去博物馆、偏爱美食打卡、不想早起、需要避开人流高峰、有老人同行需要轻松路线..."
    )
    st.session_state['user_requirements'] = user_requirements

    st.markdown("""
    <div style="background:linear-gradient(135deg,#fef3c7 0%,#fde68a 100%);border-radius:12px;padding:1rem;margin-bottom:1rem;border:1px solid #fcd34d;">
        <div style="font-weight:600;color:#b45309;margin-bottom:0.3rem;">🔧 对话式调整行程</div>
        <div style="font-size:0.85rem;color:#92400e;">已生成行程后，可以在这里输入修改需求，AI 将为您调整行程</div>
    </div>
    """, unsafe_allow_html=True)

    adjust_request = st.text_input(
        "",
        value=st.session_state.get('adjust_request', ''),
        placeholder="例如：第二天想去购物、把上午的景点换成博物馆、减少一天行程等（已有行程时生效）"
    )
    st.session_state['adjust_request'] = adjust_request

    col_adj1, col_adj2 = st.columns(2)
    with col_adj1:
        adjust_btn = st.button("🔧 调整行程")
    with col_adj2:
        reset_btn = st.button("🔄 重新规划")

    if adjust_btn and adjust_request and 'current_trip' in st.session_state:
        with st.spinner("🤖 Agent 正在调整行程..."):
            rag, planner, agent_planner, db = init_services()
            result = agent_planner.adjust_trip(st.session_state['current_trip'], adjust_request)
            if result.get("success"):
                st.session_state['current_trip'] = result.get("trip", st.session_state['current_trip'])
                st.success(result.get("message"))
                st.rerun()  # 💡 修正：升级为 st.rerun()
            else:
                st.error(result.get("message"))

    if reset_btn:
        if 'current_trip' in st.session_state:
            del st.session_state['current_trip']
        if 'user_requirements' in st.session_state:
            del st.session_state['user_requirements']
        if 'adjust_request' in st.session_state:
            del st.session_state['adjust_request']
        st.rerun()  # 💡 修正：升级为 st.rerun()

    # 输入表单 - 修改对话框和目的地选择放在一起，置于页面开始
    with st.container():
        col1, col2, col3, col4 = st.columns([2, 2, 2, 1])
        with col1:
            city = st.selectbox("📍 选择目的地", cities, index=default_city_idx)
        with col2:
            date_range = st.date_input(
                "📅 选择游玩日期",
                value=(today, today + datetime.timedelta(days=2)),
                min_value=today,
                max_value=today + datetime.timedelta(days=30)
            )
            if isinstance(date_range, tuple) and len(date_range) == 2:
                start_date, end_date = date_range
                days = (end_date - start_date).days + 1
            else:
                start_date = today
                end_date = today + datetime.timedelta(days=2)
                days = 3
        with col3:
            travelers = st.selectbox("👥 游客情况", ["1位成人", "2位成人", "3位成人", "2大1小", "2大2小"], index=1)
        with col4:
            st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
            generate = st.button("生成行程")

    budget_col1, budget_col2 = st.columns(2)
    with budget_col1:
        budget_level = st.selectbox("💰 预算偏好", ["经济型", "适中", "舒适型", "豪华型"], index=1)
    with budget_col2:
        total_budget = st.number_input("🎯 设定总预算（元）", min_value=0, max_value=100000, step=100, value=0)
    # 展示城市信息 - 直接展示，不折叠
    if city:
        city_info = rag.kb.get_city_info(city)
        if city_info:
            st.markdown(f"### ℹ️ {city} · 城市概览")
            info_cols = st.columns([2, 1])
            with info_cols[0]:
                st.markdown(f"**省份**：{city_info.get('province', '')}")
                st.markdown(f"**简介**：{city_info.get('description', '')}")
                st.markdown(f"**最佳季节**：{city_info.get('best_season', '')}")
                st.markdown(f"**气候特点**：{city_info.get('climate', '')}")
                st.markdown(f"**交通概况**：{city_info.get('transport', '')}")
            with info_cols[1]:
                foods = city_info.get("local_food", "").split("、")[:8]
                food_tags = ""
                for food in foods:
                    food_tags += f'<span style="background:#ffffff;color:#c2410c;padding:0.25rem 0.5rem;border-radius:14px;font-size:0.75rem;border:1px solid #fed7aa;display:inline-block;margin:2px;">{food}</span>'

                st.markdown(f"""
                <div style="background:linear-gradient(135deg,#fff7ed 0%,#ffedd5 100%);border-radius:10px;padding:0.8rem;border:1px solid #fed7aa;">
                    <div style="font-weight:600;color:#c2410c;margin-bottom:0.4rem;font-size:0.9rem;">🍜 特色美食</div>
                    <div style="display:flex;flex-wrap:wrap;">{food_tags}</div>
                </div>
                """, unsafe_allow_html=True)

    # 生成行程 - 使用 Agent 自主规划
    if generate:
        with st.spinner(f"🤖 正在为您规划 {city} {days} 日游..."):
            user_budget = total_budget if total_budget > 0 else None
            # 获取天气
            weather_info = get_weather(city, start_date, end_date)
            st.session_state['current_weather'] = weather_info

            trip_data = agent_planner.plan_trip(
                city=city,
                days=days,
                start_date=start_date,
                travelers=travelers,
                budget_level=budget_level,
                total_budget=user_budget,
                user_requirements=user_requirements
            )
            st.session_state['current_trip'] = trip_data
            st.session_state['current_city'] = city
            st.session_state['current_days'] = days
            st.session_state['current_travelers'] = travelers

            try:
                trip_id = db.save_trip(city, int(days), trip_data)
                st.session_state['current_trip_id'] = trip_id
            except Exception as e:
                st.warning(f"行程保存失败: {e}")

    # 展示行程
    if 'current_trip' in st.session_state and st.session_state.get('current_city') == city:
        trip_data = st.session_state['current_trip']
        display_combined_trip(trip_data)


def display_trip(trip_data: dict):
    """展示完整行程"""
    global DEFAULT_ONLINE_IMAGES
    city = trip_data.get("city", "")
    days = trip_data.get("days", 0)
    summary = trip_data.get("summary", "")
    source = trip_data.get("_source", "llm")
    note = trip_data.get("_note", "")

    # 标题和标签
    col1, col2 = st.columns([4, 1])
    with col1:
        st.markdown(f"### 🎉 {city} {days} 日游行程")
    with col2:
        if source == "llm":
            st.markdown('<span class="source-llm">✨ AI 智能生成</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="source-rule">📋 规则生成</span>', unsafe_allow_html=True)

    # ---- 1. 天气API 进阶展示板块 ----
    if 'current_weather' in st.session_state:
        st.info(
            f"🌤️ **目的地未来天气预报**：{st.session_state['current_weather']}\n\n💡 *AI 规划师已自动根据天气合理调整了户外/室内活动安排（如遇到下雨天，优先推荐室内人文或博物馆景区）。*")

    if note:
        st.info(note)

    st.markdown(f"**行程亮点：** {summary}")

    # 亮点
    highlights = trip_data.get("highlights", [])
    if highlights:
        st.markdown("#### ⭐ 行程亮点")
        highlight_cols = st.columns(len(highlights))
        for i, hl in enumerate(highlights):
            with highlight_cols[i]:
                st.markdown(f"""
                <div class="highlight-box" style="text-align:center;padding:0.8rem">
                    <b>{hl}</b>
                </div>
                """, unsafe_allow_html=True)

    # 每日行程 - 时间轴
    schedule = trip_data.get("schedule", [])
    for day_data in schedule:
        day_num = day_data.get("day", 1)
        day_title = day_data.get("title", f"第{day_num}天")
        attractions = day_data.get("attractions", [])
        meals = day_data.get("meals", {})
        transport = day_data.get("transport", "")
        budget_hint = day_data.get("budget_hint", "")

        with st.expander(f"📅 第{day_num}天 · {day_title}", expanded=True):
            # ---- 2. 进阶功能：多日游玩路径展示 ----
            route_path = " ➔ ".join([a.get("name", "") for a in attractions])
            st.markdown(f"📍 **今日最佳游览路线**：`{route_path}`")

            # 交通和预算
            info_col1, info_col2 = st.columns(2)
            with info_col1:
                if transport:
                    st.markdown(f"🚇 **交通**：{transport}")
            with info_col2:
                if budget_hint:
                    st.markdown(f"💰 **预算**：{budget_hint}")

            # 景点时间轴（完美平铺展示）
            for att in attractions:
                att_name = att.get("name", "")
                att_time = att.get("time", "")
                att_desc = att.get("description", "")
                att_tips = att.get("tips", "")
                att_duration = att.get("duration", "")
                att_price = att.get("price", "")

                # 尝试获取更多详细信息
                city_atts = []
                try:
                    city_atts = init_services()[0].kb.get_city_attractions(city)
                except Exception:
                    pass

                # 模糊包含匹配：只要两者的名称存在包含关系，即可成功关联，解决大模型加后缀导致图片匹配失败的问题
                full_att = next(
                    (a for a in city_atts if a.get("name") in att_name or att_name in a.get("name")),
                    None
                )

                # 构建图片展示
                img_path = None
                if full_att and full_att.get("image_url"):
                    rel_path = full_att["image_url"]
                    abs_path = os.path.join(os.path.dirname(__file__), rel_path)
                    if os.path.isfile(abs_path):
                        img_path = abs_path
                    elif os.path.isfile(rel_path):
                        img_path = rel_path

                # 1. 转换图片为 Base64 编码，本地无图时回退到在线精美默认分类图
                base64_img = get_image_base64(img_path) if img_path else ""
                img_src = base64_img
                if not img_src:
                    category = full_att.get("category", "自然景观") if full_att else "自然景观"
                    img_src = DEFAULT_ONLINE_IMAGES.get(category, DEFAULT_ONLINE_IMAGES["自然景观"])

                img_html = ""
                if img_src:
                    img_html = f'<img src="{img_src}" alt="{att_name}" style="width:100%;height:100%;object-fit:cover;" onerror="this.style.display=\'none\'">'

                # 2. 预先处理好文字和高亮，防止空值
                desc_text = att_desc if att_desc else (full_att.get("description", "") if full_att else "")
                tips_html = f'<div class="text-muted" style="font-size:0.9rem;margin-top:0.3rem">💡 {att_tips if att_tips else (full_att.get("tips", "") if full_att else "")}</div>' if (
                        att_tips or (full_att and full_att.get("tips"))) else ''
                highlights_html = f'<div class="card-sub" style="font-size:0.9rem">🌟 {full_att.get("highlights", "")}</div>' if (
                        full_att and full_att.get("highlights")) else ''

                baidu_url = f"https://baike.baidu.com/item/{att_name}"

                st.markdown(clean_html(f"""
                <a href="{baidu_url}" target="_blank" style="text-decoration:none;color:inherit;">
                <div class="timeline-item" style="cursor:pointer;">
                    <div style="margin-bottom:0.5rem">
                        <span class="time-chip">🕐 {att_time}</span>
                        <b class="text-primary" style="font-size:1.15rem">️ {att_name}</b>
                        <span style="font-size:0.8rem;color:#3b82f6;">🔗</span>
                        {f'<span class="price-tag">{att_price}</span>' if att_price else ''}
                        {f'<span class="rating">⭐ {att.get("rating", "")}</span>' if att.get("rating") else ''}
                        {f'  <span class="text-muted" style="font-size:0.95rem">· {att_duration}</span>' if att_duration else ''}
                    </div>
                    <div class="attraction-card" style="margin-top:0.5rem;display:flex;gap:1rem;align-items:stretch;">
                        <div style="flex:0 0 35%;border-radius:8px;overflow:hidden;min-height:160px;">{img_html}</div>
                        <div style="flex:1;display:flex;flex-direction:column;justify-content:center;">
                            <p class="text-main" style="margin:0 0 0.3rem 0;font-size:1.05rem;line-height:1.6;">{desc_text}</p>
                            {highlights_html}
                            {tips_html}
                        </div>
                    </div>
                </div>
                </a>
                """), unsafe_allow_html=True)

            # 用餐推荐
            meal_col1, meal_col2, meal_col3 = st.columns(3)
            for idx, (meal_type, icon) in enumerate([("breakfast", "🍳"), ("lunch", ""), ("dinner", "")]):
                col = [meal_col1, meal_col2, meal_col3][idx]
                with col:
                    if meals.get(meal_type):
                        st.markdown(clean_html(f"""
                        <div class="soft-box">
                            {icon} <b class="text-primary">{"早餐" if meal_type == "breakfast" else "午餐" if meal_type == "lunch" else "晚餐"}</b><br>
                            <span class="text-muted" style="font-size:0.9rem">{meals[meal_type]}</span>
                        </div>
                        """), unsafe_allow_html=True)

            # 游览路线序列化文字框
            route_html = '<div style="background:white;border-radius:12px;padding:1.5rem;border:1px solid #e5e7eb;margin-top:1rem;">'
            route_html += '<div style="font-weight:600;color:#1f2937;margin-bottom:1.2rem;font-size:1.15rem;">🚶 游览路线规划</div>'
            route_html += '<div style="display:flex;flex-direction:column;gap:0;">'
            for i, att in enumerate(attractions):
                att_name = att.get("name", "")
                att_time = att.get("time", "")
                att_duration = att.get("duration", "")
                att_desc = att.get("description", "")
                is_last = i == len(attractions) - 1
                color = '#10b981' if i == 0 else '#ef4444' if is_last else '#3b82f6'

                route_html += f'''
                <div style="display:flex;align-items:center;gap:1rem;padding:0.8rem 0;border-bottom:{'none' if is_last else '1px dashed #e5e7eb'};">
                    <div style="width:28px;height:28px;border-radius:50%;background:{color};color:white;display:flex;justify-content:center;align-items:center;font-weight:bold;font-size:12px;flex-shrink:0;border:3px solid white;box-shadow:0 2px 6px rgba(0,0,0,0.15);">{i + 1}</div>
                    <div style="flex:1;">
                        <div style="display:flex;align-items:center;gap:0.6rem;margin-bottom:0.3rem;">
                            <span style="font-weight:600;color:#1f2937;font-size:1.05rem;">{att_name}</span>
                            {f'<span style="background:#f0fdf4;color:#166534;padding:0.2rem 0.5rem;border-radius:4px;font-size:0.78rem;border:1px solid #bbf7d0;">📍 {att_time}</span>' if att_time else ''}
                        </div>
                    </div>
                </div>'''
            route_html += '</div></div>'
            st.markdown(route_html, unsafe_allow_html=True)

            # ---- 2.2 核心补回：高德中文路线连线地图 (display_trip) ----
            render_day_map(city, attractions)

    # 美食推荐
    foods = trip_data.get("food_recommendations", [])
    if foods:
        st.markdown("#### 🍜 美食推荐")
        food_cols = st.columns(4)
        for i, food in enumerate(foods):
            with food_cols[i % 4]:
                st.markdown(f"""
                <div class="card" style="text-align:center;padding:0.8rem;margin:0.4rem 0">
                    <div style="font-size:1.5rem">🍽️</div>
                    <b class="text-primary">{food}</b>
                </div>
                """, unsafe_allow_html=True)

    # 住宿推荐
    st.markdown("#### 🏨 住宿推荐")
    hotels = HOTEL_RECOMMENDATIONS.get(city, ["中心商圈特色精品酒店 / 民宿"])
    hotel_cols = st.columns(len(hotels))
    for i, hotel in enumerate(hotels):
        with hotel_cols[i % len(hotels)]:
            hotel_title = hotel.split('（')[0] if '（' in hotel else hotel
            hotel_desc = hotel.split('（')[1].replace('）', '') if '（' in hotel else '出行便利舒适首选'
            st.markdown(f"""
            <div class="card" style="text-align:center;padding:0.8rem;margin:0.4rem 0;height:120px;display:flex;flex-direction:column;justify-content:center;">
                <div style="font-size:1.5rem">🏩</div>
                <b class="text-primary" style="font-size:0.95rem;">{hotel_title}</b>
                <span class="text-muted" style="font-size:0.8rem;margin-top:0.2rem;">{hotel_desc}</span>
            </div>
            """, unsafe_allow_html=True)

    # 出行贴士
    tips = trip_data.get("travel_tips", [])
    if tips:
        st.markdown("#### 💡 出行贴士")
        for tip in tips:
            st.markdown(f"""
            <div class="tip-box">
                ✅ {tip}
            </div>
            """, unsafe_allow_html=True)

    # 导出
    trip_text = generate_readable_trip(trip_data)
    st.download_button(
        "📥 下载行程路线",
        data=trip_text,
        file_name=f"trip_{city}_{days}days.txt",
        mime="text/plain"
    )
    with export_col2:
        if st.button("🔄 重新生成行程"):
            if 'current_trip' in st.session_state:
                del st.session_state['current_trip']
            st.rerun()  # 💡 修正：st.rerun()


# 合并的行程展示函数 - 整合 Agent 自主规划和对话式调整
def display_combined_trip(trip_data: dict):
    """展示合并后的行程（包含 Agent 规划、预算、对话式调整、以及高清中文高德路线连线地图）"""
    city = trip_data.get("city", "")
    days = trip_data.get("days", 0)
    summary = trip_data.get("summary", "")
    source = trip_data.get("_source", "agent_planner")
    planning_steps = trip_data.get("_planning_steps", [])
    weather_summary = trip_data.get("_weather_summary", "")

    col1, col2 = st.columns([4, 1])
    with col1:
        st.markdown(f"### 🎉 {city} {days} 日游行程")
    with col2:
        st.markdown('<span class="source-llm">🤖 Agent 自主规划</span>', unsafe_allow_html=True)

    if planning_steps:
        st.markdown("#### 📋 规划步骤")
        for step in planning_steps:
            st.markdown(f"- {step}")

    if weather_summary:
        st.info(f"🌤️ **天气情况**：{weather_summary}")

    st.markdown(f"**行程亮点：** {summary}")

    highlights = trip_data.get("highlights", [])
    if highlights:
        st.markdown("#### ⭐ 行程亮点")
        highlight_cols = st.columns(len(highlights))
        for i, hl in enumerate(highlights):
            with highlight_cols[i]:
                st.markdown(f"""
                <div class="highlight-box" style="text-align:center;padding:0.8rem">
                    <b>{hl}</b>
                </div>
                """, unsafe_allow_html=True)

    schedule = trip_data.get("schedule", [])
    for day_data in schedule:
        day_num = day_data.get("day", 1)
        day_title = day_data.get("title", f"第{day_num}天")
        attractions = day_data.get("attractions", [])
        meals = day_data.get("meals", {})
        transport = day_data.get("transport", "")
        budget_hint = day_data.get("budget_hint", "")

        with st.expander(f"📅 第{day_num}天 · {day_title}", expanded=True):
            route_path = " ➔ ".join([a.get("name", "") for a in attractions])
            st.markdown(f"📍 **今日游览路线**：`{route_path}`")

            info_col1, info_col2 = st.columns(2)
            with info_col1:
                if transport:
                    st.markdown(f"🚇 **交通**：{transport}")
            with info_col2:
                if budget_hint:
                    st.markdown(f"💰 **预算**：{budget_hint}")

            for att in attractions:
                att_name = att.get("name", "")
                att_time = att.get("time", "")
                att_desc = att.get("description", "")
                att_tips = att.get("tips", "")
                att_duration = att.get("duration", "")
                att_price = att.get("price", "")

                city_atts = []
                try:
                    city_atts = init_services()[0].kb.get_city_attractions(city)
                except Exception:
                    pass

                full_att = next(
                    (a for a in city_atts if a.get("name") in att_name or att_name in a.get("name")),
                    None
                )

                img_path = None
                if full_att and full_att.get("image_url") and os.path.isfile(full_att["image_url"]):
                    img_path = full_att["image_url"]

                base64_img = get_image_base64(img_path) if img_path else ""
                img_src = base64_img
                if not img_src:
                    category = full_att.get("category", "自然景观") if full_att else "自然景观"
                    img_src = DEFAULT_ONLINE_IMAGES.get(category, DEFAULT_ONLINE_IMAGES["自然景观"])

                img_html = ""
                if img_src:
                    img_html = f'<img src="{img_src}" alt="{att_name}" style="width:100%;height:100%;object-fit:cover;" onerror="this.style.display=\'none\'">'

                desc_text = att_desc if att_desc else (full_att.get("description", "") if full_att else "")
                tips_html = f'<div class="text-muted" style="font-size:0.9rem;margin-top:0.3rem">💡 {att_tips if att_tips else (full_att.get("tips", "") if full_att else "")}</div>' if (
                        att_tips or (full_att and full_att.get("tips"))) else ''
                highlights_html = f'<div class="card-sub" style="font-size:0.9rem">🌟 {full_att.get("highlights", "")}</div>' if (
                        full_att and full_att.get("highlights")) else ''

                baidu_url = f"https://baike.baidu.com/item/{att_name}"

                st.markdown(clean_html(f"""
                <a href="{baidu_url}" target="_blank" style="text-decoration:none;color:inherit;">
                <div class="timeline-item" style="cursor:pointer;">
                    <div style="margin-bottom:0.5rem">
                        <span class="time-chip">🕐 {att_time}</span>
                        <b class="text-primary" style="font-size:1.15rem">️ {att_name}</b>
                        <span style="font-size:0.8rem;color:#3b82f6;">🔗</span>
                        {f'<span class="price-tag">{att_price}</span>' if att_price else ''}
                        {f'<span class="rating">⭐ {att.get("rating", "")}</span>' if att.get("rating") else ''}
                        {f'  <span class="text-muted" style="font-size:0.95rem">· {att_duration}</span>' if att_duration else ''}
                    </div>
                    <div class="attraction-card" style="margin-top:0.5rem;display:flex;gap:1rem;align-items:stretch;">
                        <div style="flex:0 0 35%;border-radius:8px;overflow:hidden;min-height:160px;">{img_html}</div>
                        <div style="flex:1;display:flex;flex-direction:column;justify-content:center;">
                            <p class="text-main" style="margin:0 0 0.3rem 0;font-size:1.05rem;line-height:1.6;">{desc_text}</p>
                            {highlights_html}
                            {tips_html}
                        </div>
                    </div>
                </div>
                </a>
                """), unsafe_allow_html=True)

            meal_col1, meal_col2, meal_col3 = st.columns(3)
            for idx, (meal_type, icon) in enumerate([("breakfast", "🍳"), ("lunch", ""), ("dinner", "")]):
                col = [meal_col1, meal_col2, meal_col3][idx]
                with col:
                    if meals.get(meal_type):
                        st.markdown(clean_html(f"""
                        <div class="soft-box">
                            {icon} <b class="text-primary">{"早餐" if meal_type == "breakfast" else "午餐" if meal_type == "lunch" else "晚餐"}</b><br>
                            <span class="text-muted" style="font-size:0.9rem">{meals[meal_type]}</span>
                        </div>
                        """), unsafe_allow_html=True)

            # ---- 2.3 核心修复：为 Agent 行程展示模块无缝补回高精度中文高德连线地图 ----
            render_day_map(city, attractions)

            route_html = '<div style="background:white;border-radius:12px;padding:1.5rem;border:1px solid #e5e7eb;margin-top:1rem;">'
            route_html += '<div style="font-weight:600;color:#1f2937;margin-bottom:1.2rem;font-size:1.15rem;">🚶 游览路线规划</div>'
            route_html += '<div style="display:flex;flex-direction:column;gap:0;">'
            for i, att in enumerate(attractions):
                att_name = att.get("name", "")
                att_time = att.get("time", "")
                att_duration = att.get("duration", "")
                att_desc = att.get("description", "")
                is_last = i == len(attractions) - 1
                color = '#10b981' if i == 0 else '#ef4444' if is_last else '#3b82f6'

                route_html += f'''
                <div style="display:flex;align-items:center;gap:1rem;padding:0.8rem 0;border-bottom:{'none' if is_last else '1px dashed #e5e7eb'};">
                    <div style="width:28px;height:28px;border-radius:50%;background:{color};color:white;display:flex;justify-content:center;align-items:center;font-weight:bold;font-size:12px;flex-shrink:0;border:3px solid white;box-shadow:0 2px 6px rgba(0,0,0,0.15);">{i + 1}</div>
                    <div style="flex:1;">
                        <div style="display:flex;align-items:center;gap:0.6rem;margin-bottom:0.3rem;">
                            <span style="font-weight:600;color:#1f2937;font-size:1.05rem;">{att_name}</span>
                            {f'<span style="background:#f0fdf4;color:#166534;padding:0.2rem 0.5rem;border-radius:4px;font-size:0.78rem;border:1px solid #bbf7d0;">📍 {att_time}</span>' if att_time else ''}
                        </div>
                    </div>
                </div>'''
            route_html += '</div></div>'
            st.markdown(route_html, unsafe_allow_html=True)

    budget_optimized = trip_data.get("_budget_optimized")
    budget_estimated = trip_data.get("_budget_estimated")

    if budget_optimized or budget_estimated:
        st.markdown("---")
        st.markdown("### 💰 预算分析")

        if budget_optimized:
            st.markdown("#### 🎯 预算优化分配")
            show_budget_chart(budget_optimized, is_optimized=True)
        elif budget_estimated:
            st.markdown("#### 📊 预算估算")
            show_budget_chart(budget_estimated, is_optimized=False)

    foods = trip_data.get("food_recommendations", [])
    if foods:
        st.markdown("#### 🍜 美食推荐")
        food_cols = st.columns(4)
        for i, food in enumerate(foods):
            with food_cols[i % 4]:
                st.markdown(f"""
                <div class="card" style="text-align:center;padding:0.8rem;margin:0.4rem 0">
                    <div style="font-size:1.5rem">🍽️</div>
                    <b class="text-primary">{food}</b>
                </div>
                """, unsafe_allow_html=True)

    hotels = HOTEL_RECOMMENDATIONS.get(city, ["中心商圈特色精品酒店 / 民宿"])
    st.markdown("#### 🏨 住宿推荐")
    hotel_cols = st.columns(len(hotels))
    for i, hotel in enumerate(hotels):
        with hotel_cols[i % len(hotels)]:
            hotel_title = hotel.split('（')[0] if '（' in hotel else hotel
            hotel_desc = hotel.split('（')[1].replace('）', '') if '（' in hotel else '出行便利舒适首选'
            st.markdown(f"""
            <div class="card" style="text-align:center;padding:0.8rem;margin:0.4rem 0;height:120px;display:flex;flex-direction:column;justify-content:center;">
                <div style="font-size:1.5rem">🏩</div>
                <b class="text-primary" style="font-size:0.95rem;">{hotel_title}</b>
                <span class="text-muted" style="font-size:0.8rem;margin-top:0.2rem;">{hotel_desc}</span>
            </div>
            """, unsafe_allow_html=True)

    tips = trip_data.get("travel_tips", [])
    if tips:
        st.markdown("#### 💡 出行贴士")
        for tip in tips:
            st.markdown(f"""
            <div class="tip-box">
                ✅ {tip}
            </div>
            """, unsafe_allow_html=True)


    # 导出
    trip_text = generate_readable_trip(trip_data)
    st.download_button(
        "📥 下载行程路线",
        data=trip_text,
        file_name=f"trip_{city}_{days}days.txt",
        mime="text/plain"
    )


def generate_readable_trip(trip_data: dict) -> str:
    """生成可读的行程文本"""
    lines = []
    lines.append("=" * 70)
    lines.append("📋 AI 智能旅游行程规划")
    lines.append("=" * 70)

    city = trip_data.get("city", "")
    days = trip_data.get("days", 0)
    budget = trip_data.get("budget", {})
    summary = trip_data.get("summary", "")

    lines.append(f"\n📍 目的地：{city}")
    lines.append(f"📅 游玩天数：{days}天")

    if summary:
        lines.append(f"\n✨ 行程亮点：{summary}")

    if budget:
        total = budget.get("total_budget", 0) or budget.get("total", 0)
        lines.append(f"💰 预估总预算：¥{total:,.2f}")

    lines.append("\n" + "=" * 70)

    schedule = trip_data.get("schedule", []) or trip_data.get("itinerary", [])
    for day_idx, day_plan in enumerate(schedule, 1):
        day_title = day_plan.get("title", f"第 {day_idx} 天")
        lines.append(f"\n📆 {day_title}")
        lines.append("-" * 50)

        route = day_plan.get("route", "")
        if route:
            lines.append(f"\n 游览路线：{route}")

        transport = day_plan.get("transport", "")
        if transport:
            lines.append(f"🚇 交通建议：{transport}")

        budget_hint = day_plan.get("budget_hint", "")
        if budget_hint:
            lines.append(f"💰 当日预算：{budget_hint}")

        meals = day_plan.get("meals", {})
        if meals:
            lines.append("\n🍽️ 用餐推荐：")
            if meals.get("breakfast"):
                lines.append(f"   🍳 早餐：{meals['breakfast']}")
            if meals.get("lunch"):
                lines.append(f"   🍲 午餐：{meals['lunch']}")
            if meals.get("dinner"):
                lines.append(f"   🍱 晚餐：{meals['dinner']}")

        activities = day_plan.get("activities", [])
        if activities:
            lines.append("\n🎯 行程安排：")
            for activity in activities:
                time = activity.get("time", "")
                name = activity.get("name", "")
                desc = activity.get("description", "")
                cost = activity.get("cost", "")
                duration = activity.get("duration", "")

                if time:
                    lines.append(f"\n   ⏰ {time}")
                lines.append(f"   🏛️ {name}")
                if duration:
                    lines.append(f"      ⏱️ {duration}")
                if desc:
                    lines.append(f"      {desc}")
                if cost:
                    lines.append(f"      💸 {cost}")

    tips = trip_data.get("travel_tips", "")
    if tips:
        lines.append("\n" + "=" * 70)
        lines.append("💡 出行贴士")
        lines.append("-" * 50)
        if isinstance(tips, list):
            for tip in tips:
                lines.append(f"✅ {tip}")
        else:
            lines.append(tips)

    highlights = trip_data.get("highlights", [])
    if highlights:
        lines.append("\n" + "=" * 70)
        lines.append("⭐ 行程亮点")
        lines.append("-" * 50)
        for hl in highlights:
            lines.append(f"• {hl}")

    lines.append("\n" + "=" * 70)
    lines.append("🎉 祝您旅途愉快！")
    lines.append("=" * 70)

    return "\n".join(lines)


def show_budget_chart(budget_data: dict, is_optimized: bool):
    """展示预算饼图"""
    if is_optimized:
        labels = ["交通", "餐饮", "住宿", "门票", "其他"]
        values = [
            budget_data.get("transport", 0),
            budget_data.get("food", 0),
            budget_data.get("hotel", 0),
            budget_data.get("entrance", 0),
            budget_data.get("other", 0),
        ]
        total = budget_data.get("total", 0)
        hotel_level = budget_data.get("hotel_level", "")

        st.markdown(f"**设定预算：** ¥{total:,.2f}")
        if hotel_level:
            st.markdown(f"**推荐住宿档次：** {hotel_level}")
            st.markdown(f"**每日餐饮预算：** ¥{budget_data.get('daily_food', 0):,.2f}")
    else:
        breakdown = budget_data.get("breakdown", {})
        labels = list(breakdown.keys())
        values = [breakdown[k].get("amount", 0) for k in labels]
        total = budget_data.get("total_budget", 0)
        daily = budget_data.get("daily_budget", 0)

        st.markdown(f"**估算总预算：** ¥{total:,.2f}")
        st.markdown(f"**日均预算：** ¥{daily:,.2f}")

    colors = [
        "#6366f1",
        "#f97316",
        "#10b981",
        "#ec4899",
        "#8b5cf6"
    ]

    try:
        import plotly.graph_objects as go

        df = []
        for label, value in zip(labels, values):
            if value > 0:
                df.append({"category": label, "amount": value, "percentage": round(value / total * 100, 1)})

        if not df:
            st.markdown("暂无预算数据")
            return

        fig = go.Figure()

        fig.add_trace(go.Pie(
            labels=[d["category"] for d in df],
            values=[d["amount"] for d in df],
            hole=0.6,
            marker=dict(
                colors=colors[:len(df)],
                line=dict(color='#ffffff', width=3)
            ),
            text=[d["category"] for d in df],
            textposition='outside',
            textinfo='none',
            hoverinfo='label+percent+value',
            hovertemplate='<b>%{label}</b><br>金额: ¥%{value:,.2f}<br>占比: %{percent:.1f}%',
            pull=[0.08] * len(df),
            rotation=90
        ))

        fig.add_trace(go.Pie(
            labels=[d["category"] for d in df],
            values=[d["amount"] for d in df],
            hole=0.75,
            marker=dict(
                colors=colors[:len(df)],
                line=dict(color='rgba(255,255,255,0.3)', width=1)
            ),
            text=[f'{d["percentage"]:.1f}%' for d in df],
            textposition='inside',
            textinfo='text',
            hoverinfo='none',
            pull=[0.02] * len(df),
            rotation=90
        ))

        fig.update_layout(
            title=dict(
                text="💰 预算分配",
                font=dict(size=20, color='#1e293b', weight='bold'),
                x=0.5,
                y=0.92,
                pad=dict(t=10)
            ),
            legend=dict(
                orientation="v",
                yanchor="middle",
                y=0.5,
                xanchor="right",
                x=1.3,
                font=dict(size=13, color='#334155'),
                itemsizing='constant',
                itemwidth=30,
                traceorder='normal',
                bordercolor='rgba(0,0,0,0.1)',
                borderwidth=1,
                bgcolor='rgba(255,255,255,0.7)'
            ),
            width=550,
            height=480,
            margin=dict(l=20, r=120, t=80, b=40),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            hoverlabel=dict(
                bgcolor='#1e293b',
                font=dict(color='#ffffff', size=13),
                bordercolor='#334155'
            )
        )

        fig.add_annotation(
            text=f"<span style='font-size:14px;color:#64748b'>总计预算</span><br><span style='font-size:28px;color:#1e40af;font-weight:bold'>¥{total:,.0f}</span>",
            x=0.5,
            y=0.5,
            showarrow=False,
            textangle=0,
            align='center'
        )

        st.plotly_chart(fig)
    except ImportError:
        try:
            import matplotlib.pyplot as plt
            plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
            plt.rcParams['axes.unicode_minus'] = False

            fig, ax = plt.subplots(figsize=(5, 5), dpi=100)

            wedges, texts, autotexts = ax.pie(
                values,
                labels=labels,
                colors=colors[:len(labels)],
                autopct='%1.1f%%',
                startangle=90,
                radius=0.85,
                textprops={'fontsize': 10, 'fontweight': 'bold', 'color': '#1e293b'},
                wedgeprops={'edgecolor': '#ffffff', 'linewidth': 3},
                pctdistance=0.7,
                labeldistance=1.15
            )

            for text in texts:
                text.set_color('#475569')
                text.set_fontsize(11)

            for autotext in autotexts:
                autotext.set_color('#fff')
                autotext.set_fontweight('bold')
                autotext.set_fontsize(10)

            ax.set_aspect('equal')

            centre_circle = plt.Circle((0, 0), 0.55, color='white', fc='white', linewidth=0)
            fig.gca().add_artist(centre_circle)

            ax.text(0, 0, f'¥{total:,.0f}', ha='center', va='center',
                    fontsize=18, fontweight='bold', color='#1e40af')
            ax.text(0, -0.2, '总计预算', ha='center', va='center',
                    fontsize=10, color='#64748b')

            plt.title("💰 预算分配", fontsize=16, fontweight='bold', pad=25, color='#1e293b')

            plt.tight_layout()
            st.pyplot(fig)
        except ImportError:
            st.markdown("⚠️ 需要安装 matplotlib 或 plotly 才能显示预算饼图")

    for i, (label, value) in enumerate(zip(labels, values)):
        if value > 0:
            percentage = (value / total * 100) if total > 0 else 0
            st.markdown(f"- **{label}**：¥{value:,.2f} ({percentage:.1f}%)")


# ============ 知识库问答页面 ============
def render_qa():
    st.markdown("## 💬 景点知识库问答")
    st.markdown("输入您想了解的景点问题，AI 将基于知识库为您解答")

    rag, planner, _, db = init_services()
    cities = ["所有城市"] + list(rag.kb.cities.keys())

    col1, col2 = st.columns([4, 1])
    with col1:
        question = st.text_input("🔍 输入您的问题",
                                 placeholder="例如：黄鹤楼门票多少钱？/ 西湖有什么好玩的？",
                                 value=st.session_state.get('qa_question', ''))
    with col2:
        city_filter = st.selectbox("📍 城市筛选", cities, index=0)

    ask = st.button("💡 提问")

    # 示例问题
    st.markdown("#### 💡 示例问题")
    example_q = [
        "黄鹤楼门票多少钱？开放时间是什么时候？",
        "西湖有哪些必去的景点？",
        "去北京玩3天，有什么推荐？",
        "成都大熊猫基地什么时候去最好？",
        "鼓浪屿有什么好玩的？要多久？",
    ]
    for q in example_q:
        if st.button(f"👉 {q}", key=q):
            question = q
            st.session_state['qa_question'] = q
            ask = True

    if ask and question:
        with st.spinner("正在检索知识库并生成回答..."):
            city = None if city_filter == "所有城市" else city_filter
            qa_context = rag.answer_question(question, city=city)
            answer = planner.answer_with_context(
                question,
                qa_context["context"],
                city=city
            )

            # 保存记录
            try:
                db.save_qa(
                    question=question,
                    answer=answer.get("answer", ""),
                    city=city or "",
                    context=qa_context["context"][:2000],
                    source=answer.get("has_llm", False)
                )
            except Exception:
                pass

            # 展示回答
            st.markdown("### 📝 AI 回答")
            if answer.get("has_llm"):
                st.markdown('<span class="source-llm">✨ AI 智能回答</span>', unsafe_allow_html=True)
            else:
                st.markdown('<span class="source-rule">📋 基于知识库生成</span>', unsafe_allow_html=True)

            st.markdown(answer.get("answer", ""))

            # 展示参考文档
            if qa_context.get("results"):
                st.markdown("---")
                st.markdown("### 📚 参考文档")
                for i, r in enumerate(qa_context["results"]):
                    doc = r["doc"]
                    title = doc.get("title", doc.get("meta", {}).get("name", f"文档{i + 1}"))
                    score = r["score"]
                    source = r["source"]
                    content = doc.get("content", "")[:300]

                    with st.expander(f"📄 {title} · 相关度: {score:.3f} · 来源: {source}"):
                        st.markdown(f"```\n{content}...\n```")


# ============ 知识库浏览页面 ============
def render_knowledge_browser():
    st.markdown("## 📚 知识库浏览")
    st.markdown("探索所有支持城市的完整景点信息")

    rag, planner, _, db = init_services()
    cities = list(rag.kb.cities.keys())

    col1, col2 = st.columns([2, 3])
    with col1:
        selected_city = st.selectbox("🏙️ 选择城市", cities, index=0)
    with col2:
        search_key = st.text_input("🔍 景点搜索", placeholder="输入景点名称或关键词...")

    city_info = rag.kb.get_city_info(selected_city)
    if city_info:
        desc = city_info.get('description', '')
        best_season = city_info.get('best_season', '')
        climate = city_info.get('climate', '')
        transport = city_info.get('transport', '')
        typical_days = city_info.get('typical_days', '')

        html_parts = []
        html_parts.append(
            '<div style="background:white;border-radius:12px;padding:1.3rem;margin:0.5rem 0;border:1px solid #e5e7eb;">')
        html_parts.append('<div style="display:flex;align-items:flex-start;gap:1.2rem;">')
        html_parts.append(
            '<div style="width:52px;height:52px;border-radius:12px;background:linear-gradient(135deg,#6366f1 0%,#8b5cf6 100%);display:flex;justify-content:center;align-items:center;font-size:2rem;flex-shrink:0;">🏙️</div>')
        html_parts.append('<div style="flex:1;">')
        html_parts.append(
            '<h3 style="margin:0 0 0.3rem 0;color:#1f2937;font-size:1.25rem;font-weight:700;">' + selected_city + '</h3>')
        html_parts.append(
            '<p style="margin:0 0 0.8rem 0;color:#4b5563;line-height:1.5;font-size:0.95rem;">' + desc + '</p>')
        html_parts.append(
            '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:0.4rem;">')

        html_parts.append(
            '<div style="background:linear-gradient(135deg,#fef3c7 0%,#fde68a 100%);padding:0.5rem 0.7rem;border-radius:8px;border:1px solid #fcd34d;">')
        html_parts.append(
            '<div style="font-size:0.7rem;color:#92400e;font-weight:500;margin-bottom:0.1rem;">🌸 最佳季节</div>')
        html_parts.append('<div style="font-size:0.85rem;color:#78350f;">' + best_season + '</div>')
        html_parts.append('</div>')

        html_parts.append(
            '<div style="background:linear-gradient(135deg,#dbeafe 0%,#bfdbfe 100%);padding:0.5rem 0.7rem;border-radius:8px;border:1px solid #93c5fd;">')
        html_parts.append(
            '<div style="font-size:0.7rem;color:#1d4ed8;font-weight:500;margin-bottom:0.1rem;">🌡️ 气候特点</div>')
        html_parts.append('<div style="font-size:0.85rem;color:#1e40af;">' + climate + '</div>')
        html_parts.append('</div>')

        html_parts.append(
            '<div style="background:linear-gradient(135deg,#d1fae5 0%,#a7f3d0 100%);padding:0.5rem 0.7rem;border-radius:8px;border:1px solid #6ee7b7;">')
        html_parts.append(
            '<div style="font-size:0.7rem;color:#059669;font-weight:500;margin-bottom:0.1rem;">🚇 交通概况</div>')
        html_parts.append('<div style="font-size:0.85rem;color:#047857;">' + transport + '</div>')
        html_parts.append('</div>')

        html_parts.append(
            '<div style="background:linear-gradient(135deg,#f3e8ff 0%,#e9d5ff 100%);padding:0.5rem 0.7rem;border-radius:8px;border:1px solid #c4b5fd;">')
        html_parts.append(
            '<div style="font-size:0.7rem;color:#7c3aed;font-weight:500;margin-bottom:0.1rem;">⏱️ 建议游玩</div>')
        html_parts.append('<div style="font-size:0.85rem;color:#6d28d9;">' + typical_days + '</div>')
        html_parts.append('</div>')

        html_parts.append('</div></div></div></div>')

        st.markdown(''.join(html_parts), unsafe_allow_html=True)

        foods = city_info.get("local_food", "").split("、")
        if foods:
            food_tags_parts = []
            for food in foods[:6]:
                food_tags_parts.append(
                    '<span style="background:linear-gradient(135deg,#fff7ed 0%,#ffedd5 100%);padding:0.4rem 0.8rem;border-radius:16px;border:1px solid #fed7aa;font-size:0.9rem;color:#c2410c;font-weight:500;">🍽️ ' + food + '</span>')

            food_html = []
            food_html.append(
                '<div style="background:white;border-radius:12px;padding:1rem;margin:0.5rem 0;border:1px solid #fcd34d;">')
            food_html.append(
                '<div style="font-weight:600;color:#92400e;margin-bottom:0.5rem;font-size:1rem;">🍜 特色美食</div>')
            food_html.append('<div style="display:flex;flex-wrap:wrap;gap:0.4rem;">')
            food_html.extend(food_tags_parts)
            food_html.append('</div></div>')

            st.markdown(''.join(food_html), unsafe_allow_html=True)

    attractions = rag.kb.get_city_attractions(selected_city)
    if attractions:
        categories = sorted(set(a.get("category", "") for a in attractions))
        categories.insert(0, "全部")
        selected_category = st.selectbox("🏷️ 分类筛选", categories, index=0)

        filtered = attractions
        if search_key:
            filtered = [a for a in attractions
                        if search_key in a.get("name", "") or
                        search_key in a.get("description", "") or
                        search_key in a.get("category", "")]
        if selected_category != "全部":
            filtered = [a for a in filtered if a.get("category") == selected_category]

        st.markdown(f"### 🎴 景点列表（共 {len(filtered)} 个）")

        for i in range(0, len(filtered), 3):
            cols = st.columns(3)
            for j in range(3):
                if i + j < len(filtered):
                    with cols[j]:
                        att = filtered[i + j]
                        rating = att.get("rating", 4.5)
                        image_url = att.get("image_url", "")

                        base64_img = get_image_base64(image_url)
                        img_src = base64_img
                        if not img_src:
                            category = att.get("category", "自然景观")
                            img_src = DEFAULT_ONLINE_IMAGES.get(category, DEFAULT_ONLINE_IMAGES["自然景观"])

                        att_name = att.get("name", "")
                        att_category = att.get("category", "")
                        att_price = att.get("price", "")
                        att_duration = att.get("duration", "")
                        att_desc = att.get("description", "")[:100]
                        att_location = att.get("location", "")
                        att_hours = att.get("opening_hours", "")
                        att_highlights = att.get("highlights", "")[:50]
                        att_tips = att.get("tips", "")[:60]
                        rating_str = str(rating)

                        img_html = ""
                        if img_src:
                            img_html = '<div style="width:100%;height:160px;border-radius:10px;overflow:hidden;margin-bottom:0.7rem;"><img src="' + img_src + '" alt="' + att_name + '" style="width:100%;height:100%;object-fit:cover;"></div>'

                        card_parts = []
                        card_parts.append(
                            '<div style="background:white;border-radius:12px;padding:1rem;border:1px solid #e5e7eb;">')
                        card_parts.append(img_html)
                        card_parts.append(
                            '<h5 style="margin:0 0 0.3rem 0;color:#1f2937;font-size:1.05rem;font-weight:600;text-align:center;">🏛️ ' + att_name + '</h5>')
                        card_parts.append('<div style="text-align:center;margin-bottom:0.4rem;">')
                        card_parts.append(
                            '<span style="background:linear-gradient(135deg,#fef3c7 0%,#fde68a 100%);padding:0.2rem 0.5rem;border-radius:12px;font-size:0.8rem;color:#92400e;font-weight:500;">⭐ ' + rating_str + '</span>')
                        card_parts.append(
                            '<span style="background:#f1f5f9;padding:0.2rem 0.5rem;border-radius:12px;font-size:0.8rem;color:#64748b;margin-left:0.3rem;">' + att_category + '</span>')
                        card_parts.append('</div>')
                        card_parts.append(
                            '<div style="font-size:0.85rem;color:#64748b;text-align:center;margin-bottom:0.6rem;">')
                        card_parts.append('🎫 ' + att_price + ' · ⏱️ ' + att_duration)
                        card_parts.append('</div>')
                        card_parts.append(
                            '<p style="font-size:0.88rem;color:#475569;margin:0 0 0.4rem 0;line-height:1.4;">' + att_desc + '...</p>')
                        card_parts.append(
                            '<div style="font-size:0.82rem;color:#059669;margin:0 0 0.2rem 0;">📍 ' + att_location + '</div>')
                        card_parts.append(
                            '<div style="font-size:0.82rem;color:#64748b;margin:0 0 0.5rem 0;">🕐 ' + att_hours + '</div>')
                        card_parts.append(
                            '<div style="background:linear-gradient(135deg,#f0fdf4 0%,#dcfce7 100%);padding:0.4rem;border-radius:6px;border:1px solid #bbf7d0;">')
                        card_parts.append(
                            '<span style="font-size:0.7rem;color:#059669;font-weight:500;">🌟 亮点：</span>')
                        card_parts.append(
                            '<span style="font-size:0.82rem;color:#047857;">' + att_highlights + '...</span>')
                        card_parts.append('</div>')
                        card_parts.append(
                            '<div style="background:linear-gradient(135deg,#fef9c3 0%,#fef08a 100%);padding:0.4rem;border-radius:6px;margin-top:0.3rem;border:1px solid #fde047;">')
                        card_parts.append(
                            '<span style="font-size:0.7rem;color:#ca8a04;font-weight:500;">💡 贴士：</span>')
                        card_parts.append('<span style="font-size:0.8rem;color:#a16207;">' + att_tips + '...</span>')
                        card_parts.append('</div>')
                        card_parts.append('</div>')

                        st.markdown(''.join(card_parts), unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 📊 知识库统计")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("🏙️ 覆盖城市", len(cities))
    with col2:
        total_atts = sum(len(rag.kb.get_city_attractions(c)) for c in cities)
        st.metric("🎴 景点总数", total_atts)
    with col3:
        st.metric("📄 知识文档", len(rag.kb.documents))


# ============ 历史记录页面 ============
def render_history():
    st.markdown("## 📜 历史记录")
    st.markdown("查看和管理您之前生成的行程")

    rag, planner, _, db = init_services()

    # Tab 切换
    tab1, tab2 = st.tabs(["📋 行程记录", "💬 问答记录"])

    with tab1:
        trips = db.list_trips(limit=30)
        if not trips:
            st.info("暂无行程记录，去「行程规划」生成一个吧！")
        else:
            st.success(f"共有 {len(trips)} 条行程记录")

            for trip in trips:
                with st.expander(f"📅 {trip['city']} {trip['days']}天 · 生成于 {trip['created_at']}"):
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        if trip.get("travelers"):
                            st.caption(f"👥 游客: {trip['travelers']}")
                        if trip.get("budget"):
                            st.caption(f"💰 预算偏好: {trip['budget']}")

                        # 展示行程
                        full_trip = db.get_trip(trip["id"])
                        if full_trip:
                            st.markdown(f"**{full_trip['trip_data'].get('summary', '')}**")
                            # 简要展示
                            schedule = full_trip["trip_data"].get("schedule", [])
                            for day_atts_raw in schedule:
                                # 兼容不同版本的 schedule 数据读取
                                day_atts = day_atts_raw.get("attractions", []) if isinstance(day_atts_raw,
                                                                                             dict) else day_atts_raw
                                day_atts_names = [a.get("name", "") if isinstance(a, dict) else str(a) for a in
                                                  day_atts]
                                st.markdown(
                                    f"- 第{day_atts_raw.get('day', 1) if isinstance(day_atts_raw, dict) else 1}天: {' → '.join(day_atts_names)}")
                    with col2:
                        if st.button(f"🗑️ 删除", key=f"del_trip_{trip['id']}"):
                            db.delete_trip(trip["id"])
                            st.success("已删除")
                            st.rerun()  # 💡 修正：st.rerun()

    with tab2:
        qa_records = db.list_qa(limit=50)
        if not qa_records:
            st.info("暂无问答记录，去「景点问答」提问吧！")
        else:
            for qa in qa_records:
                with st.expander(f"❓ {qa['question']}"):
                    st.markdown(f"**回答：**\n{qa['answer']}")
                    st.caption(f"📍 {qa.get('city', '-')} · 🕐 {qa['created_at']}")


# ============ 主函数 ============
def main():
    render_sidebar()

    current_page = st.session_state.get('current_page', '首页')

    if "首页" in current_page:
        render_home()
    elif "行程规划" in current_page:
        render_trip_planner()
    elif "景点问答" in current_page:
        render_qa()
    elif "知识库浏览" in current_page:
        render_knowledge_browser()
    elif "历史记录" in current_page:
        render_history()


if __name__ == "__main__":
    main()