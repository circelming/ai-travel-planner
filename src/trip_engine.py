"""
行程规划引擎：LLM 调用 + 结构化输出
"""
import json
import os
import re
import sys
import time
from typing import Dict, List, Optional, Any

sys.path.insert(0, os.path.dirname(__file__))
from config import API_KEY, LLM_MODEL


class LLMClient:
    """DashScope LLM 客户端封装"""

    def __init__(self):
        self.api_key = API_KEY
        self.model = LLM_MODEL
        self.available = bool(self.api_key and not self.api_key.startswith("sk-your"))
        if not self.available:
            print(f"[LLM] 提示：请设置 DASHSCOPE_API_KEY 环境变量以启用 {self.model} 模型")

    def call(self, messages: List[Dict], temperature: float = 0.7,
             max_tokens: int = 2000, max_retries: int = 3) -> Optional[str]:
        """调用 LLM，返回文本内容（失败时返回 None）"""
        if not self.available:
            return None

        try:
            import dashscope

            # 使用 DashScope 兼容 OpenAI 的调用方式
            response = dashscope.Generation.call(
                model=self.model,
                messages=messages,
                result_format="message",
                temperature=temperature,
                max_tokens=max_tokens,
                api_key=self.api_key,
            )

            # 解析响应
            if response.status_code == 200:
                return response.output.choices[0].message.content
            else:
                print(f"[LLM] 调用失败: {response.status_code} - {response.message}")
                return None

        except ImportError:
            print("[LLM] dashscope 未安装，无法调用 LLM")
            return None
        except Exception as e:
            print(f"[LLM] 调用异常: {e}")
            return None

    def call_with_retry(self, messages: List[Dict], temperature: float = 0.7,
                        max_tokens: int = 2000) -> Optional[str]:
        """带重试的 LLM 调用"""
        for attempt in range(3):
            try:
                result = self.call(messages, temperature=temperature, max_tokens=max_tokens)
                if result:
                    return result
            except Exception as e:
                print(f"[LLM] 第 {attempt + 1} 次调用异常: {e}")
                time.sleep(1)
        return None


class TripPlanner:
    """行程规划引擎"""

    def __init__(self, rag_engine=None):
        self.llm = LLMClient()
        self.rag = rag_engine

    def generate_trip(self, city: str, days: int,
                      travelers: str = "2位成人",
                      budget: str = "适中") -> Dict:
        """
        生成完整行程
        """
        # 获取 RAG 上下文
        if self.rag:
            context_data = self.rag.get_trip_context(city, days)
            context = context_data["context"]
            city_info = context_data["city_info"]
            attractions = context_data["attractions"]
        else:
            context = f"{city}旅游信息"
            city_info = {}
            attractions = []

        # 构建 prompt
        system_prompt = """你是一位专业的旅游规划师，擅长根据目的地、天数、游客情况定制合理的行程。
要求：
1. 每天安排2-4个主要景点，搭配合理的用餐时间
2. 景点之间的顺序考虑地理位置和交通便利
3. 行程张弛有度，不要太赶也不要太空
4. 推荐当地特色美食和餐厅
5. 给出实用的出行小贴士

输出必须是结构化的 JSON 格式，不要有额外的文字说明，JSON 结构如下：
{
  "city": "城市名",
  "days": 天数,
  "summary": "行程简介（50字左右）",
  "highlights": ["亮点1", "亮点2", "亮点3"],
  "schedule": [
    {
      "day": 1,
      "title": "第1天主题",
      "attractions": [
        {"name": "景点名", "time": "09:00-11:00", "duration": "2小时", "description": "简短介绍", "tips": "游览建议"}
      ],
      "meals": {"breakfast": "推荐", "lunch": "推荐", "dinner": "推荐"},
      "transport": "当天的交通建议",
      "budget_hint": "当天花费估算"
    }
  ],
  "food_recommendations": ["美食1", "美食2"],
  "travel_tips": ["贴士1", "贴士2"]
}"""

        user_prompt = f"""请为以下用户生成详细的旅游行程：
目的地：{city}
游玩天数：{days}天
游客情况：{travelers}
预算偏好：{budget}

【参考信息】
{context}

请严格按照要求输出 JSON 格式。"""

        # 调用 LLM
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        llm_result = None
        if self.llm.available:
            llm_result = self.llm.call_with_retry(messages, temperature=0.6, max_tokens=3000)

        # 解析或生成备选行程
        trip_data = self._parse_or_generate(llm_result, city, days, city_info, attractions)
        return trip_data

    def _parse_or_generate(self, llm_text: Optional[str], city: str, days: int,
                           city_info: Dict, attractions: List[Dict]) -> Dict:
        """解析 LLM 输出的 JSON，失败时使用规则生成备选"""
        # 尝试从 LLM 文本中提取 JSON
        parsed = None
        if llm_text:
            parsed = self._extract_json(llm_text)

        if parsed:
            # 确保有必要字段
            parsed["_source"] = "llm"
            parsed["_city_info"] = city_info
            parsed["_attractions"] = attractions
            return parsed

        # 规则生成备选行程
        return self._generate_rule_based(city, days, city_info, attractions)

    def _extract_json(self, text: str) -> Optional[Dict]:
        """从文本中提取 JSON 对象"""
        if not text:
            return None

        # 尝试直接解析
        try:
            return json.loads(text)
        except Exception:
            pass

        # 尝试提取 ```json ... ```
        match = re.search(r"```json\s*([\s\S]*?)\s*```", text)
        if match:
            try:
                return json.loads(match.group(1))
            except Exception:
                pass

        # 尝试提取 ``` ... ```
        match = re.search(r"```\s*([\s\S]*?)\s*```", text)
        if match:
            try:
                return json.loads(match.group(1))
            except Exception:
                pass

        # 查找第一个 { 和最后一个 }
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except Exception:
                pass

        return None

    def _generate_rule_based(self, city: str, days: int, city_info: Dict,
                             attractions: List[Dict]) -> Dict:
        """规则生成的备选行程 - 保证系统即使无 LLM 也可用"""
        # 平均分配景点
        if not attractions:
            attractions = [{"name": f"{city}景点{i}", "category": "景点",
                            "rating": 4.5, "price": "免费",
                            "duration": "2小时", "description": f"{city}著名景点",
                            "highlights": "游览体验", "tips": "建议白天前往",
                            "opening_hours": "8:00-18:00",
                            "location": f"{city}市区"} for i in range(max(3, days * 2))]

        # 每天分配景点
        per_day = max(2, len(attractions) // days)
        schedule = []
        idx = 0

        for d in range(1, days + 1):
            day_atts = []
            # 上午景点
            if idx < len(attractions):
                a = attractions[idx]
                day_atts.append({
                    "name": a.get("name", ""),
                    "time": "09:00-11:30",
                    "duration": a.get("duration", "2.5小时"),
                    "description": a.get("description", ""),
                    "tips": a.get("tips", ""),
                    "rating": a.get("rating", 4.5),
                    "price": a.get("price", "免费"),
                    "image_prompt": a.get("image_prompt", ""),
                    "image_url": a.get("image_url", ""),
                })
                idx += 1
            # 下午景点
            if idx < len(attractions):
                a = attractions[idx]
                day_atts.append({
                    "name": a.get("name", ""),
                    "time": "14:00-17:00",
                    "duration": a.get("duration", "3小时"),
                    "description": a.get("description", ""),
                    "tips": a.get("tips", ""),
                    "rating": a.get("rating", 4.5),
                    "price": a.get("price", "免费"),
                    "image_prompt": a.get("image_prompt", ""),
                    "image_url": a.get("image_url", ""),
                })
                idx += 1
            # 晚间活动
            evening_attractions = [a for a in attractions if
                                   any(k in a.get("name", "") for k in ["街", "夜景", "夜", "夜市"])]
            if evening_attractions and d == days:
                a = evening_attractions[0]
                day_atts.append({
                    "name": a.get("name", ""),
                    "time": "19:00-21:00",
                    "duration": "2小时",
                    "description": "体验当地夜生活",
                    "tips": "注意安全",
                    "rating": a.get("rating", 4.5),
                    "price": "免费",
                    "image_prompt": a.get("image_prompt", ""),
                    "image_url": a.get("image_url", ""),
                })

            # 生成当天推荐
            local_food = city_info.get("local_food", "当地特色美食") if city_info else ""
            schedule.append({
                "day": d,
                "title": f"第{d}天 · {city}深度游",
                "attractions": day_atts,
                "meals": {
                    "breakfast": "酒店早餐或当地早餐",
                    "lunch": f"推荐：{local_food.split('、')[0] if local_food else '当地特色菜'}",
                    "dinner": f"推荐：{local_food.split('、')[1] if '、' in local_food else '特色餐厅'}"
                },
                "transport": "地铁/打车为主，景点间合理安排",
                "budget_hint": "中等消费水平"
            })

        # 亮点和贴士
        highlights = [f"{a['name']}" for a in attractions[:3]]
        highlights.extend([
            f"{city}特色美食体验",
            f"{city}城市文化探索",
        ])

        tips = [
            f"建议{city_info.get('best_season', '春秋季')}前往最佳" if city_info else "建议春秋季前往",
            "提前预订热门景点门票",
            "随身携带常用药品和雨具",
            "注意保管随身财物",
            "景点游览建议错峰出行",
        ]

        food_list = local_food.split("、") if local_food else ["当地特色菜", "小吃一条街"]

        return {
            "city": city,
            "days": days,
            "summary": f"{city}{days}日深度游行程，涵盖主要景点和特色美食",
            "highlights": highlights[:5],
            "schedule": schedule,
            "food_recommendations": food_list[:8],
            "travel_tips": tips,
            "_source": "rule_based",
            "_city_info": city_info,
            "_attractions": attractions,
            "_note": "（提示：未检测到 DashScope API Key，使用规则生成的备选行程。配置 API Key 可获得更智能的规划）"
        }

    def answer_with_context(self, question: str, context: str, city: Optional[str] = None) -> Dict:
        """
        基于上下文生成问答回复
        """
        system_prompt = """你是一位专业的旅游顾问，擅长回答旅游相关问题。
要求：
1. 基于提供的参考文档回答问题
2. 如果参考文档中有相关信息，优先使用
3. 如果参考文档没有相关信息，使用你的常识补充
4. 回答要具体、实用、友好
5. 适当使用表情符号让内容更生动"""

        user_prompt = f"""用户问题：{question}
{'所在城市：' + city if city else ''}

【参考信息】
{context}

请根据以上信息回答用户问题，要求：
- 语言自然，条理清晰
- 包含具体建议
- 如参考信息不够，请补充合理内容"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        llm_answer = None
        if self.llm.available:
            llm_answer = self.llm.call_with_retry(messages, temperature=0.7, max_tokens=1500)

        # 构建返回
        return {
            "question": question,
            "context": context,
            "answer": llm_answer or self._generate_fallback_answer(question, context),
            "has_llm": self.llm.available and llm_answer is not None,
        }

    def _generate_fallback_answer(self, question: str, context: str) -> str:
        """生成简单的备选回答"""
        # 提取参考文档中的信息片段
        lines = context.split("\n")
        relevant = [l for l in lines if any(k in l for k in ["景点", "介绍", "门票", "开放", "地址"])]

        answer_parts = [f"**关于您的问题：{question}**\n"]
        if relevant:
            answer_parts.append("📋 参考信息：")
            answer_parts.extend([f"- {l.strip()}" for l in relevant[:8] if l.strip()])
        else:
            # 提取内容部分
            content_match = context[:500]
            answer_parts.append("📋 参考摘要：")
            answer_parts.append(content_match)

        answer_parts.append("\n💡 建议：")
        answer_parts.append("1. 出行前查询景点最新开放时间和门票信息")
        answer_parts.append("2. 合理安排行程，避免过于紧凑")
        answer_parts.append("3. 关注当地天气，准备合适的衣物")
        answer_parts.append("4. 随身携带常用物品和证件")

        return "\n".join(answer_parts)


class AgentPlanner:
    """
    Agent 自主规划器 - 整合多种工具实现完整行程规划
    包含：查知识库+调天气+排路线+算预算+对话式调整
    """

    def __init__(self, rag_engine=None):
        self.llm = LLMClient()
        self.rag = rag_engine
        self.tools = None
        self._init_tools()

    def _init_tools(self):
        """延迟初始化工具"""
        try:
            from tools import init_tools
            self.tools = init_tools()
        except ImportError:
            print("[Agent] 工具模块未找到")
            self.tools = None

    def plan_trip(self, city: str, days: int, start_date=None, travelers: str = "2位成人",
                  budget_level: str = "适中", total_budget: float = None, user_requirements: str = "") -> Dict:
        """
        Agent 自主规划完整行程
        流程：查知识库 → 调天气 → 排路线 → 算预算
        """
        planning_steps = []

        planning_steps.append("📚 步骤1/4：查询景点知识库")
        context_data = self.rag.get_trip_context(city, days) if self.rag else {
            "city_info": {},
            "attractions": [],
            "context": f"{city}旅游信息"
        }
        city_info = context_data["city_info"]
        attractions = context_data["attractions"]

        weather_summary = ""
        if self.tools and self.tools.get("weather") and start_date:
            planning_steps.append("🌤️ 步骤2/4：查询天气信息")
            from datetime import timedelta
            end_date = start_date + timedelta(days=days - 1)
            weather_result = self.tools["weather"].get_weather(city, start_date, end_date)
            weather_summary = weather_result.get("summary", "")

        planning_steps.append("🗺️ 步骤3/4：规划路线与时间安排")
        trip_data = self._generate_trip_with_context(city, days, travelers, budget_level,
                                                     context_data, weather_summary, user_requirements)

        planning_steps.append("💰 步骤4/4：计算预算分配")
        if self.tools and self.tools.get("budget"):
            att_count = sum(len(day.get("attractions", [])) for day in trip_data.get("schedule", []))
            if total_budget:
                budget_result = self.tools["budget"].optimize_budget(total_budget, city, days,
                                                                    self._parse_travelers(travelers), att_count)
                trip_data["_budget_optimized"] = budget_result
                trip_data["_budget_source"] = "optimized"
            else:
                budget_result = self.tools["budget"].estimate_total_budget(city, days,
                                                                          self._parse_travelers(travelers),
                                                                          budget_level, att_count)
                trip_data["_budget_estimated"] = budget_result
                trip_data["_budget_source"] = "estimated"

        trip_data["_planning_steps"] = planning_steps
        trip_data["_weather_summary"] = weather_summary
        trip_data["_source"] = "agent_planner"

        return trip_data

    def _parse_travelers(self, travelers: str) -> int:
        """解析游客数量"""
        for word in ["成人", "人", "位", "名"]:
            if word in travelers:
                try:
                    import re
                    match = re.search(r'(\d+)', travelers)
                    return int(match.group(1)) if match else 2
                except:
                    return 2
        return 2

    def _generate_trip_with_context(self, city: str, days: int, travelers: str, budget_level: str,
                                    context_data: Dict, weather_summary: str, user_requirements: str = "") -> Dict:
        """生成带天气和上下文的行程"""
        context = context_data["context"]
        city_info = context_data["city_info"]
        attractions = context_data["attractions"]

        if not self.llm.available:
            planner = TripPlanner(self.rag)
            return planner._generate_rule_based(city, days, city_info, attractions)

        system_prompt = """你是一位专业的旅游规划师，擅长根据目的地、天数、游客情况和天气条件定制合理的行程。
要求：
1. 每天安排2-4个主要景点，搭配合理的用餐时间
2. 景点之间的顺序考虑地理位置和交通便利
3. 行程张弛有度，不要太赶也不要太空
4. 推荐当地特色美食和餐厅
5. 根据天气情况调整户外活动/室内活动比例
6. 给出实用的出行小贴士和预算估算
7. 如果是雨天，优先安排博物馆、室内景点等

输出必须是结构化的 JSON 格式，不要有额外的文字说明，JSON 结构如下：
{
  "city": "城市名",
  "days": 天数,
  "summary": "行程简介（50字左右）",
  "highlights": ["亮点1", "亮点2", "亮点3"],
  "schedule": [
    {
      "day": 1,
      "title": "第1天主题",
      "attractions": [
        {"name": "景点名", "time": "09:00-11:00", "duration": "2小时", "description": "简短介绍", "tips": "游览建议", "price": "门票价格"}
      ],
      "meals": {"breakfast": "推荐", "lunch": "推荐", "dinner": "推荐"},
      "transport": "当天的交通建议",
      "budget_hint": "当天花费估算"
    }
  ],
  "food_recommendations": ["美食1", "美食2"],
  "travel_tips": ["贴士1", "贴士2"]
}"""

        weather_note = f"\n【天气情况】{weather_summary}\n请根据天气合理调整行程安排，雨天优先安排室内活动。" if weather_summary else ""

        requirements_note = f"\n【用户特殊需求】{user_requirements}\n请在规划时充分考虑用户的特殊需求。" if user_requirements else ""

        user_prompt = f"""请为以下用户生成详细的旅游行程：
目的地：{city}
游玩天数：{days}天
游客情况：{travelers}
预算偏好：{budget_level}

【参考信息】
{context}
{weather_note}
{requirements_note}

请严格按照要求输出 JSON 格式。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        llm_result = self.llm.call_with_retry(messages, temperature=0.6, max_tokens=3500)

        if llm_result:
            parsed = self._extract_json(llm_result)
            if parsed:
                parsed["_city_info"] = city_info
                parsed["_attractions"] = attractions
                return parsed

        return TripPlanner(self.rag)._generate_rule_based(city, days, city_info, attractions)

    def _extract_json(self, text: str) -> Optional[Dict]:
        """从文本中提取 JSON 对象"""
        if not text:
            return None
        try:
            return json.loads(text)
        except Exception:
            pass
        match = re.search(r"```json\s*([\s\S]*?)\s*```", text)
        if match:
            try:
                return json.loads(match.group(1))
            except Exception:
                pass
        match = re.search(r"```\s*([\s\S]*?)\s*```", text)
        if match:
            try:
                return json.loads(match.group(1))
            except Exception:
                pass
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except Exception:
                pass
        return None

    def adjust_trip(self, trip_data: Dict, user_request: str) -> Dict:
        """
        对话式调整行程
        根据用户请求修改现有行程
        """
        if not self.llm.available:
            return {
                "success": False,
                "message": "需要配置 DashScope API Key 才能使用对话式调整功能",
                "trip": trip_data
            }

        city = trip_data.get("city", "")
        days = trip_data.get("days", 0)
        schedule = trip_data.get("schedule", [])

        schedule_text = ""
        for day in schedule:
            day_num = day.get("day", 0)
            title = day.get("title", "")
            att_names = [a.get("name", "") for a in day.get("attractions", [])]
            schedule_text += f"第{day_num}天({title}): {' → '.join(att_names)}\n"

        system_prompt = """你是一位专业的旅游行程调整专家。
用户已经有一个基础行程，现在提出修改要求，请你根据要求调整行程。
要求：
1. 理解用户的修改意图（如：增加景点、减少景点、调整时间、替换景点等）
2. 在保持整体行程合理性的前提下进行调整
3. 输出调整后的完整行程，格式与原行程一致
4. 如果无法满足用户要求，说明原因并给出替代方案

输出必须是结构化的 JSON 格式，不要有额外的文字说明，JSON 结构如下：
{
  "city": "城市名",
  "days": 天数,
  "summary": "行程简介",
  "highlights": ["亮点1", "亮点2"],
  "schedule": [
    {
      "day": 1,
      "title": "第1天主题",
      "attractions": [
        {"name": "景点名", "time": "09:00-11:00", "duration": "2小时", "description": "简短介绍", "tips": "游览建议"}
      ],
      "meals": {"breakfast": "推荐", "lunch": "推荐", "dinner": "推荐"},
      "transport": "交通建议",
      "budget_hint": "花费估算"
    }
  ],
  "food_recommendations": ["美食1"],
  "travel_tips": ["贴士1"]
}"""

        user_prompt = f"""现有行程：
城市：{city}
天数：{days}天
日程安排：
{schedule_text}

用户修改请求：{user_request}

请根据用户请求调整行程，输出调整后的完整行程 JSON。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        llm_result = self.llm.call_with_retry(messages, temperature=0.5, max_tokens=3000)

        if llm_result:
            parsed = self._extract_json(llm_result)
            if parsed:
                for key in ["_city_info", "_attractions", "_weather_summary", "_budget_estimated", "_budget_optimized"]:
                    if key in trip_data:
                        parsed[key] = trip_data[key]
                parsed["_source"] = "agent_adjusted"
                parsed["_adjustment_history"] = trip_data.get("_adjustment_history", []) + [user_request]
                return {
                    "success": True,
                    "message": "行程已根据您的要求调整",
                    "trip": parsed
                }

        return {
            "success": False,
            "message": "调整失败，无法理解或满足您的修改要求",
            "trip": trip_data
        }


def init_planner(rag_engine=None) -> TripPlanner:
    """初始化行程规划器"""
    return TripPlanner(rag_engine=rag_engine)


def init_agent_planner(rag_engine=None) -> AgentPlanner:
    """初始化 Agent 规划器"""
    return AgentPlanner(rag_engine=rag_engine)


if __name__ == "__main__":
    from rag_engine import init_rag
    rag = init_rag()

    planner = init_agent_planner(rag)
    result = planner.plan_trip("武汉", 3)
    print(f"Agent 行程规划完成: {result['city']} {result['days']}天")
    print(f"规划步骤: {result.get('_planning_steps')}")
    print(f"天气: {result.get('_weather_summary', '未查询')}")

    adjusted = planner.adjust_trip(result, "把第二天的行程改成以购物为主")
    print(f"\n调整结果: {adjusted.get('message')}")
    print(f"调整后来源: {adjusted.get('trip', {}).get('_source')}")
