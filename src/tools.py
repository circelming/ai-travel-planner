"""
工具模块 - 提供各种外部工具调用能力
包括：天气查询、交通估算、餐饮推荐、预算计算等
"""
import json
import os
import sys
import urllib.request
import ssl
from typing import Dict, List, Optional
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(__file__))
from config import CITY_COORDS


class WeatherTool:
    """天气查询工具"""

    def __init__(self):
        self.base_url = "https://api.open-meteo.com/v1/forecast"

    def get_weather(self, city_name: str, start_date: date, end_date: date) -> Dict:
        """获取指定城市在指定日期范围内的天气预测"""
        center = CITY_COORDS.get(city_name, [30.5928, 114.3055])
        s_str = start_date.strftime("%Y-%m-%d")
        e_str = end_date.strftime("%Y-%m-%d")

        url = f"{self.base_url}?latitude={center[0]}&longitude={center[1]}&daily=weather_code,temperature_2m_max,temperature_2m_min&timezone=Asia%2FShanghai&start_date={s_str}&end_date={e_str}"

        try:
            context = ssl._create_unverified_context()
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, context=context, timeout=5) as response:
                data = json.loads(response.read().decode())

            daily = data.get("daily", {})
            times = daily.get("time", [])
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

            weather_days = []
            for i in range(min(len(times), len(codes))):
                weather_days.append({
                    "date": times[i],
                    "description": weather_desc.get(codes[i], "🌤️ 晴好"),
                    "temp_min": t_min[i] if i < len(t_min) else 0,
                    "temp_max": t_max[i] if i < len(t_max) else 0,
                    "weather_code": codes[i]
                })

            return {
                "success": True,
                "city": city_name,
                "weather": weather_days,
                "summary": ", ".join([f"{d['date'][5:]} {d['description']}" for d in weather_days])
            }
        except Exception as e:
            return {
                "success": False,
                "city": city_name,
                "error": str(e),
                "weather": [],
                "summary": f"天气查询失败: {str(e)}"
            }

    def get_weather_summary(self, city_name: str, start_date: date, end_date: date) -> str:
        """获取天气摘要文本"""
        result = self.get_weather(city_name, start_date, end_date)
        return result.get("summary", "")


class TransportTool:
    """交通估算工具"""

    def __init__(self):
        self.city_transport_costs = {
            "北京": {"subway": 5, "taxi_start": 13, "taxi_per_km": 2.3, "inter_city": 30},
            "上海": {"subway": 4, "taxi_start": 14, "taxi_per_km": 2.5, "inter_city": 35},
            "武汉": {"subway": 3, "taxi_start": 10, "taxi_per_km": 2.0, "inter_city": 20},
            "西安": {"subway": 3, "taxi_start": 10, "taxi_per_km": 1.8, "inter_city": 18},
            "成都": {"subway": 3, "taxi_start": 9, "taxi_per_km": 1.9, "inter_city": 18},
            "杭州": {"subway": 3, "taxi_start": 11, "taxi_per_km": 2.5, "inter_city": 25},
            "重庆": {"subway": 3, "taxi_start": 10, "taxi_per_km": 2.0, "inter_city": 20},
            "厦门": {"subway": 3, "taxi_start": 10, "taxi_per_km": 2.0, "inter_city": 20},
            "桂林": {"subway": 2, "taxi_start": 9, "taxi_per_km": 1.8, "inter_city": 15},
            "苏州": {"subway": 3, "taxi_start": 10, "taxi_per_km": 2.0, "inter_city": 20},
            "三亚": {"subway": 3, "taxi_start": 10, "taxi_per_km": 2.5, "inter_city": 30},
            "大理": {"subway": 2, "taxi_start": 8, "taxi_per_km": 1.8, "inter_city": 15},
        }

    def estimate_daily_transport(self, city_name: str, attractions_count: int, travelers: int = 2) -> Dict:
        """估算每日交通费用"""
        costs = self.city_transport_costs.get(city_name, self.city_transport_costs["武汉"])
        avg_trips_per_day = attractions_count + 1
        subway_cost = costs["subway"] * avg_trips_per_day * travelers
        taxi_cost = costs["taxi_start"] * 2 + costs["taxi_per_km"] * 5 * travelers
        total = subway_cost + taxi_cost

        return {
            "city": city_name,
            "travelers": travelers,
            "subway_estimate": round(subway_cost, 2),
            "taxi_estimate": round(taxi_cost, 2),
            "total_estimate": round(total, 2),
            "breakdown": {
                "地铁": f"{subway_cost:.1f}元 ({costs['subway']}元/次 × {avg_trips_per_day}次 × {travelers}人)",
                "打车": f"{taxi_cost:.1f}元 (起步价{costs['taxi_start']}元 + 约{costs['taxi_per_km']}元/km)",
            }
        }

    def estimate_total_transport(self, city_name: str, days: int, attractions_count: int, travelers: int = 2) -> Dict:
        """估算总交通费用"""
        daily = self.estimate_daily_transport(city_name, attractions_count, travelers)
        return {
            "city": city_name,
            "days": days,
            "travelers": travelers,
            "daily_estimate": daily["total_estimate"],
            "total_estimate": round(daily["total_estimate"] * days, 2),
            "breakdown": daily["breakdown"]
        }


class FoodTool:
    """餐饮推荐工具"""

    def __init__(self):
        self.city_foods = {
            "武汉": {"breakfast": [{"name": "热干面", "price": 6, "desc": "武汉特色早餐"},
                                  {"name": "豆皮", "price": 8, "desc": "三鲜豆皮"},
                                  {"name": "面窝", "price": 3, "desc": "油炸面食"}],
                    "lunch": [{"name": "武昌鱼", "price": 68, "desc": "清蒸武昌鱼"},
                               {"name": "排骨藕汤", "price": 58, "desc": "湖北特色汤品"},
                               {"name": "洪山菜苔", "price": 38, "desc": "武汉名菜"}],
                    "dinner": [{"name": "小龙虾", "price": 128, "desc": "麻辣小龙虾"},
                                {"name": "烧烤", "price": 80, "desc": "武汉烧烤"},
                                {"name": "户部巷小吃", "price": 50, "desc": "小吃集合"}]},
            "北京": {"breakfast": [{"name": "豆汁焦圈", "price": 15, "desc": "老北京特色"},
                                  {"name": "煎饼果子", "price": 12, "desc": "街头早餐"},
                                  {"name": "包子", "price": 8, "desc": "京味包子"}],
                    "lunch": [{"name": "北京烤鸭", "price": 298, "desc": "全聚德烤鸭"},
                               {"name": "炸酱面", "price": 38, "desc": "老北京炸酱面"},
                               {"name": "涮羊肉", "price": 168, "desc": "铜锅涮肉"}],
                    "dinner": [{"name": "卤煮火烧", "price": 35, "desc": "老北京小吃"},
                                {"name": "爆肚", "price": 58, "desc": "北京特色"},
                                {"name": "炒肝", "price": 25, "desc": "传统小吃"}]},
            "上海": {"breakfast": [{"name": "生煎包", "price": 12, "desc": "上海生煎"},
                                  {"name": "小笼包", "price": 28, "desc": "南翔小笼"},
                                  {"name": "豆浆油条", "price": 8, "desc": "传统早餐"}],
                    "lunch": [{"name": "红烧肉", "price": 68, "desc": "本帮红烧肉"},
                               {"name": "响油鳝糊", "price": 78, "desc": "上海名菜"},
                               {"name": "糟溜鱼片", "price": 58, "desc": "本帮菜"}],
                    "dinner": [{"name": "蟹粉小笼", "price": 48, "desc": "时令美食"},
                                {"name": "油爆虾", "price": 88, "desc": "上海名菜"},
                                {"name": "本帮菜套餐", "price": 128, "desc": "经典本帮"}]},
            "西安": {"breakfast": [{"name": "肉夹馍", "price": 15, "desc": "腊汁肉夹馍"},
                                  {"name": "羊肉泡馍", "price": 35, "desc": "西安名吃"},
                                  {"name": "胡辣汤", "price": 12, "desc": "河南风味"}],
                    "lunch": [{"name": "凉皮", "price": 12, "desc": "秦镇凉皮"},
                               {"name": "臊子面", "price": 25, "desc": "陕西面食"},
                               {"name": "biangbiang面", "price": 28, "desc": "陕西宽面"}],
                    "dinner": [{"name": "烤串", "price": 80, "desc": "西安烧烤"},
                                {"name": "葫芦头", "price": 38, "desc": "西安特色"},
                                {"name": "水盆羊肉", "price": 45, "desc": "澄城水盆"}]},
            "成都": {"breakfast": [{"name": "锅盔", "price": 8, "desc": "军屯锅盔"},
                                  {"name": "担担面", "price": 15, "desc": "川味面食"},
                                  {"name": "龙抄手", "price": 22, "desc": "成都名吃"}],
                    "lunch": [{"name": "麻婆豆腐", "price": 38, "desc": "川菜经典"},
                               {"name": "回锅肉", "price": 48, "desc": "川菜代表"},
                               {"name": "宫保鸡丁", "price": 45, "desc": "川菜经典"}],
                    "dinner": [{"name": "火锅", "price": 158, "desc": "成都火锅"},
                                {"name": "串串香", "price": 98, "desc": "特色串串"},
                                {"name": "冒菜", "price": 58, "desc": "成都冒菜"}]},
            "杭州": {"breakfast": [{"name": "小笼包", "price": 20, "desc": "杭州小笼"},
                                  {"name": "片儿川", "price": 18, "desc": "杭州特色面"},
                                  {"name": "葱包桧", "price": 6, "desc": "杭州小吃"}],
                    "lunch": [{"name": "西湖醋鱼", "price": 88, "desc": "杭州名菜"},
                               {"name": "龙井虾仁", "price": 128, "desc": "杭州名菜"},
                               {"name": "东坡肉", "price": 68, "desc": "经典名菜"}],
                    "dinner": [{"name": "叫花鸡", "price": 168, "desc": "杭州名菜"},
                                {"name": "杭帮菜套餐", "price": 158, "desc": "地道杭帮"},
                                {"name": "知味观小吃", "price": 68, "desc": "百年老店"}]},
            "重庆": {"breakfast": [{"name": "小面", "price": 12, "desc": "重庆小面"},
                                  {"name": "酸辣粉", "price": 15, "desc": "酸辣可口"},
                                  {"name": "抄手", "price": 18, "desc": "重庆抄手"}],
                    "lunch": [{"name": "火锅", "price": 168, "desc": "重庆火锅"},
                               {"name": "江湖菜", "price": 88, "desc": "地道江湖"},
                               {"name": "酸菜鱼", "price": 78, "desc": "重庆特色"}],
                    "dinner": [{"name": "烧烤", "price": 98, "desc": "重庆烧烤"},
                                {"name": "串串", "price": 88, "desc": "重庆串串"},
                                {"name": "烤鱼", "price": 128, "desc": "万州烤鱼"}]},
            "厦门": {"breakfast": [{"name": "沙茶面", "price": 18, "desc": "厦门特色"},
                                  {"name": "面线糊", "price": 15, "desc": "闽南小吃"},
                                  {"name": "花生汤", "price": 12, "desc": "传统甜点"}],
                    "lunch": [{"name": "海蛎煎", "price": 35, "desc": "闽南名吃"},
                               {"name": "姜母鸭", "price": 68, "desc": "闽南名菜"},
                               {"name": "土笋冻", "price": 38, "desc": "特色小吃"}],
                    "dinner": [{"name": "海鲜大排档", "price": 188, "desc": "新鲜海鲜"},
                                {"name": "鼓浪屿小吃", "price": 68, "desc": "岛上美食"},
                                {"name": "佛跳墙", "price": 268, "desc": "闽菜经典"}]},
            "桂林": {"breakfast": [{"name": "米粉", "price": 8, "desc": "桂林米粉"},
                                  {"name": "恭城油茶", "price": 12, "desc": "特色饮品"},
                                  {"name": "糯米饭", "price": 6, "desc": "街头小吃"}],
                    "lunch": [{"name": "啤酒鱼", "price": 98, "desc": "阳朔特色"},
                               {"name": "荔浦芋扣肉", "price": 58, "desc": "桂林名菜"},
                               {"name": "田螺酿", "price": 38, "desc": "桂林特色"}],
                    "dinner": [{"name": "桂林米粉", "price": 15, "desc": "正宗米粉"},
                                {"name": "全州醋血鸭", "price": 88, "desc": "桂林特色"},
                                {"name": "农家菜", "price": 78, "desc": "地道农家"}]},
            "苏州": {"breakfast": [{"name": "哑巴生煎", "price": 20, "desc": "苏州生煎"},
                                  {"name": "奥灶面", "price": 28, "desc": "昆山特色"},
                                  {"name": "小笼包", "price": 22, "desc": "苏式小笼"}],
                    "lunch": [{"name": "松鼠桂鱼", "price": 168, "desc": "苏菜经典"},
                               {"name": "响油鳝糊", "price": 78, "desc": "苏州名菜"},
                               {"name": "清炒虾仁", "price": 68, "desc": "苏帮菜"}],
                    "dinner": [{"name": "藏书羊肉", "price": 128, "desc": "苏州特色"},
                                {"name": "苏帮菜套餐", "price": 158, "desc": "正宗苏帮"},
                                {"name": "观前街小吃", "price": 58, "desc": "老字号"}]},
            "三亚": {"breakfast": [{"name": "海南粉", "price": 15, "desc": "海南特色"},
                                  {"name": "抱罗粉", "price": 18, "desc": "海南名吃"},
                                  {"name": "清补凉", "price": 12, "desc": "海南甜品"}],
                    "lunch": [{"name": "文昌鸡", "price": 128, "desc": "海南四大名菜"},
                               {"name": "和乐蟹", "price": 168, "desc": "海南四大名菜"},
                               {"name": "加积鸭", "price": 98, "desc": "海南四大名菜"}],
                    "dinner": [{"name": "海鲜大餐", "price": 268, "desc": "新鲜海鲜"},
                                {"name": "椰子鸡", "price": 158, "desc": "海南特色"},
                                {"name": "东山羊", "price": 188, "desc": "海南四大名菜"}]},
            "大理": {"breakfast": [{"name": "过桥米线", "price": 28, "desc": "云南名吃"},
                                  {"name": "饵块", "price": 12, "desc": "云南小吃"},
                                  {"name": "稀豆粉", "price": 8, "desc": "大理特色"}],
                    "lunch": [{"name": "酸辣鱼", "price": 78, "desc": "大理特色"},
                               {"name": "白族八大碗", "price": 158, "desc": "白族盛宴"},
                               {"name": "砂锅鱼", "price": 88, "desc": "洱海特色"}],
                    "dinner": [{"name": "烤乳扇", "price": 38, "desc": "大理特色"},
                                {"name": "云南菜套餐", "price": 128, "desc": "地道滇味"},
                                {"name": "古城小吃", "price": 58, "desc": "古城美食"}]},
        }

    def get_food_recommendations(self, city_name: str, meal_type: str = "all") -> List[Dict]:
        """获取餐饮推荐"""
        city_food = self.city_foods.get(city_name, self.city_foods["武汉"])
        if meal_type == "all":
            result = []
            for mt in ["breakfast", "lunch", "dinner"]:
                for food in city_food.get(mt, []):
                    food["meal_type"] = mt
                    result.append(food)
            return result
        return [{"meal_type": meal_type, **f} for f in city_food.get(meal_type, [])]

    def estimate_daily_food(self, city_name: str, travelers: int = 2, budget_level: str = "适中") -> Dict:
        """估算每日餐饮费用"""
        city_food = self.city_foods.get(city_name, self.city_foods["武汉"])
        multipliers = {"经济型": 0.6, "适中": 1.0, "舒适型": 1.5, "豪华型": 2.5}
        multiplier = multipliers.get(budget_level, 1.0)

        avg_breakfast = sum(f["price"] for f in city_food["breakfast"]) / len(city_food["breakfast"])
        avg_lunch = sum(f["price"] for f in city_food["lunch"]) / len(city_food["lunch"])
        avg_dinner = sum(f["price"] for f in city_food["dinner"]) / len(city_food["dinner"])

        total = (avg_breakfast + avg_lunch + avg_dinner) * travelers * multiplier

        return {
            "city": city_name,
            "travelers": travelers,
            "budget_level": budget_level,
            "breakfast_estimate": round(avg_breakfast * travelers * multiplier, 2),
            "lunch_estimate": round(avg_lunch * travelers * multiplier, 2),
            "dinner_estimate": round(avg_dinner * travelers * multiplier, 2),
            "total_estimate": round(total, 2),
            "breakdown": {
                "早餐": f"{avg_breakfast * travelers * multiplier:.1f}元",
                "午餐": f"{avg_lunch * travelers * multiplier:.1f}元",
                "晚餐": f"{avg_dinner * travelers * multiplier:.1f}元",
            }
        }


class BudgetTool:
    """预算计算工具"""

    def __init__(self):
        self.transport_tool = TransportTool()
        self.food_tool = FoodTool()
        self.hotel_prices = {
            "北京": {"经济型": 200, "适中": 450, "舒适型": 800, "豪华型": 1500},
            "上海": {"经济型": 220, "适中": 500, "舒适型": 900, "豪华型": 1800},
            "武汉": {"经济型": 150, "适中": 300, "舒适型": 500, "豪华型": 1000},
            "西安": {"经济型": 130, "适中": 280, "舒适型": 450, "豪华型": 800},
            "成都": {"经济型": 160, "适中": 350, "舒适型": 600, "豪华型": 1200},
            "杭州": {"经济型": 180, "适中": 400, "舒适型": 700, "豪华型": 1400},
            "重庆": {"经济型": 150, "适中": 320, "舒适型": 550, "豪华型": 1000},
            "厦门": {"经济型": 180, "适中": 420, "舒适型": 750, "豪华型": 1500},
            "桂林": {"经济型": 120, "适中": 260, "舒适型": 450, "豪华型": 800},
            "苏州": {"经济型": 160, "适中": 380, "舒适型": 650, "豪华型": 1200},
            "三亚": {"经济型": 200, "适中": 500, "舒适型": 1000, "豪华型": 2000},
            "大理": {"经济型": 140, "适中": 300, "舒适型": 550, "豪华型": 1000},
        }

    def estimate_total_budget(self, city_name: str, days: int, travelers: int = 2,
                              budget_level: str = "适中", attractions_count: int = 6) -> Dict:
        """估算总预算"""
        transport = self.transport_tool.estimate_total_transport(city_name, days, attractions_count, travelers)
        food = self.food_tool.estimate_daily_food(city_name, travelers, budget_level)
        hotel_price = self.hotel_prices.get(city_name, self.hotel_prices["武汉"]).get(budget_level, 300)
        hotel = hotel_price * (days - 1)

        entrance_fees = self._estimate_entrance_fees(city_name, attractions_count, travelers)
        other = (transport["total_estimate"] + food["total_estimate"] * days) * 0.15

        total = transport["total_estimate"] + food["total_estimate"] * days + hotel + entrance_fees + other

        return {
            "city": city_name,
            "days": days,
            "travelers": travelers,
            "budget_level": budget_level,
            "total_budget": round(total, 2),
            "daily_budget": round(total / days, 2),
            "breakdown": {
                "交通": {"amount": round(transport["total_estimate"], 2), "percentage": round(transport["total_estimate"] / total * 100, 1)},
                "餐饮": {"amount": round(food["total_estimate"] * days, 2), "percentage": round(food["total_estimate"] * days / total * 100, 1)},
                "住宿": {"amount": round(hotel, 2), "percentage": round(hotel / total * 100, 1)},
                "门票": {"amount": round(entrance_fees, 2), "percentage": round(entrance_fees / total * 100, 1)},
                "其他": {"amount": round(other, 2), "percentage": round(other / total * 100, 1)},
            },
            "details": {
                "transport": transport,
                "food": food,
                "hotel_nights": days - 1,
                "hotel_price_per_night": hotel_price,
                "entrance_fees": entrance_fees,
                "other": other,
            }
        }

    def _estimate_entrance_fees(self, city_name: str, attractions_count: int, travelers: int) -> float:
        """估算门票费用"""
        avg_ticket_prices = {
            "北京": 80, "上海": 60, "武汉": 40, "西安": 70,
            "成都": 50, "杭州": 60, "重庆": 30, "厦门": 45,
            "桂林": 55, "苏州": 50, "三亚": 80, "大理": 40,
        }
        avg_price = avg_ticket_prices.get(city_name, 50)
        return avg_price * attractions_count * travelers

    def optimize_budget(self, total_budget: float, city_name: str, days: int,
                        travelers: int = 2, attractions_count: int = 6) -> Dict:
        """根据总预算优化各项分配"""
        transport = self.transport_tool.estimate_total_transport(city_name, days, attractions_count, travelers)
        min_transport = transport["total_estimate"] * 0.7
        max_transport = transport["total_estimate"] * 1.3

        hotel_price = self.hotel_prices.get(city_name, self.hotel_prices["武汉"])
        hotel_options = list(hotel_price.values())

        remaining_after_transport = total_budget - min_transport

        best_allocation = None
        min_diff = float("inf")

        for opt_hotel in hotel_options:
            hotel_total = opt_hotel * (days - 1)
            food_budget = (remaining_after_transport - hotel_total) * 0.4
            entrance_budget = (remaining_after_transport - hotel_total) * 0.3
            other_budget = (remaining_after_transport - hotel_total) * 0.3

            total = min_transport + hotel_total + food_budget + entrance_budget + other_budget
            diff = abs(total - total_budget)

            if diff < min_diff:
                min_diff = diff
                best_allocation = {
                    "transport": round(min_transport, 2),
                    "food": round(food_budget, 2),
                    "hotel": round(hotel_total, 2),
                    "entrance": round(entrance_budget, 2),
                    "other": round(other_budget, 2),
                    "total": round(total, 2),
                    "hotel_level": next(k for k, v in hotel_price.items() if v == opt_hotel),
                    "daily_food": round(food_budget / days, 2),
                }

        return best_allocation or {
            "transport": round(total_budget * 0.2, 2),
            "food": round(total_budget * 0.3, 2),
            "hotel": round(total_budget * 0.35, 2),
            "entrance": round(total_budget * 0.1, 2),
            "other": round(total_budget * 0.05, 2),
            "total": total_budget,
        }


def init_tools():
    """初始化所有工具"""
    return {
        "weather": WeatherTool(),
        "transport": TransportTool(),
        "food": FoodTool(),
        "budget": BudgetTool(),
    }


if __name__ == "__main__":
    tools = init_tools()
    print("工具初始化完成")

    weather = tools["weather"]
    result = weather.get_weather("武汉", date.today(), date.today() + timedelta(days=3))
    print(f"天气查询: {result.get('summary')}")

    transport = tools["transport"]
    result = transport.estimate_total_transport("武汉", 3, 6, 2)
    print(f"交通估算: {result.get('total_estimate')}元")

    food = tools["food"]
    result = food.estimate_daily_food("武汉", 2, "适中")
    print(f"餐饮估算: {result.get('total_estimate')}元/天")

    budget = tools["budget"]
    result = budget.estimate_total_budget("武汉", 3, 2, "适中", 6)
    print(f"总预算: {result.get('total_budget')}元")

    optimized = budget.optimize_budget(3000, "武汉", 3, 2, 6)
    print(f"预算优化: {optimized}")
