"""
RAG 检索模块：ChromaDB + DashScope Embedding
"""
import json
import os
import sys
from typing import List, Dict, Optional, Tuple

sys.path.insert(0, os.path.dirname(__file__))
from config import (
    KNOWLEDGE_DIR, CHROMA_DIR, API_KEY,
    EMBEDDING_MODEL, TOP_K, SCORE_THRESHOLD
)


class KnowledgeBase:
    """知识库管理器 - 加载景点知识数据"""

    def __init__(self):
        self.docs_path = os.path.join(KNOWLEDGE_DIR, "attractions_knowledge.json")
        self.simple_path = os.path.join(KNOWLEDGE_DIR, "attractions_simple.json")
        self.cities_path = os.path.join(KNOWLEDGE_DIR, "cities_info.json")
        self.documents = []
        self.attractions = []
        self.cities = {}
        self._load()

    def _load(self):
        """加载知识库数据"""
        if os.path.exists(self.docs_path):
            with open(self.docs_path, "r", encoding="utf-8") as f:
                self.documents = json.load(f)
        if os.path.exists(self.simple_path):
            with open(self.simple_path, "r", encoding="utf-8") as f:
                self.attractions = json.load(f)
        if os.path.exists(self.cities_path):
            with open(self.cities_path, "r", encoding="utf-8") as f:
                self.cities = json.load(f)

    def get_city_attractions(self, city_name: str) -> List[Dict]:
        """获取指定城市的所有景点"""
        return [a for a in self.attractions if a["city"] == city_name]

    def get_city_info(self, city_name: str) -> Optional[Dict]:
        """获取城市信息"""
        return self.cities.get(city_name)

    def search_by_keyword(self, query: str, city: Optional[str] = None,
                          top_k: int = TOP_K) -> List[Tuple[Dict, float]]:
        """
        关键词匹配检索（作为 embedding 的备用方案）
        """
        results = []
        for doc in self.documents:
            if city and doc.get("city") != city:
                continue
            # 简单的关键词频率打分
            content = doc.get("content", "") + " " + doc.get("title", "")
            score = sum(content.count(q) for q in query if len(q) > 0) / max(len(query), 1)
            if score > 0:
                results.append((doc, score))
        # 排序取前N
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]


class EmbeddingRAG:
    """基于向量的 RAG 检索 - 使用 DashScope Embedding + ChromaDB"""

    def __init__(self, use_vector_db: bool = True):
        self.kb = KnowledgeBase()
        self.use_vector_db = use_vector_db and API_KEY and not API_KEY.startswith("sk-your")
        self.collection = None
        self._dashscope_available = False

        if self.use_vector_db:
            self._init_vector_db()
        else:
            print("[RAG] 未配置 API Key，将使用关键词匹配模式")

    def _init_vector_db(self):
        """初始化向量数据库"""
        try:
            import chromadb
            from chromadb.utils import embedding_functions

            self._dashscope_available = True

            # 使用 DashScope Embedding
            try:
                ef = embedding_functions.DashScopeEmbeddingFunction(
                    api_key=API_KEY,
                    model_name=EMBEDDING_MODEL
                )
            except Exception as e:
                print(f"[RAG] DashScope embedding 初始化失败: {e}")
                ef = None

            # 初始化 ChromaDB
            client = chromadb.PersistentClient(path=CHROMA_DIR)
            self.collection = client.get_or_create_collection(
                name="travel_attractions",
                embedding_function=ef,
                metadata={"hnsw:space": "cosine"}
            )

            # 如果文档数不一样，重新构建
            current_count = self.collection.count()
            expected_count = len(self.kb.documents)

            if current_count != expected_count:
                print(f"[RAG] 构建向量索引中...（{expected_count} 篇文档）")
                self._build_index()
            else:
                print(f"[RAG] 使用已构建的向量索引（{current_count} 篇文档）")

        except ImportError:
            print("[RAG] ChromaDB 未安装，使用关键词匹配模式")
            self.use_vector_db = False
            self._dashscope_available = False
        except Exception as e:
            print(f"[RAG] 向量库初始化异常: {e}，使用关键词匹配模式")
            self.use_vector_db = False
            self._dashscope_available = False

    def _build_index(self):
        """将知识库文档构建向量索引"""
        if not self.collection or not self.kb.documents:
            return

        # 清空现有数据
        try:
            self.collection.delete(ids=[f"doc_{i}" for i in range(self.collection.count())])
        except Exception:
            pass

        ids = [f"doc_{i}" for i in range(len(self.kb.documents))]
        documents = [d.get("content", "") for d in self.kb.documents]
        metadatas = []
        for d in self.kb.documents:
            meta = {
                "city": d.get("city", ""),
                "type": d.get("type", ""),
                "title": d.get("title", ""),
            }
            # 添加额外元数据
            if "meta" in d and d["meta"]:
                m = d["meta"]
                meta["name"] = m.get("name", "")
                meta["category"] = m.get("category", "")
                meta["rating"] = m.get("rating", "")
                meta["price"] = m.get("price", "")
            metadatas.append(meta)

        try:
            # 分批添加以避免 API 超限
            batch_size = 16
            for i in range(0, len(documents), batch_size):
                self.collection.add(
                    ids=ids[i:i + batch_size],
                    documents=documents[i:i + batch_size],
                    metadatas=metadatas[i:i + batch_size]
                )
            print(f"[RAG] 向量索引构建完成，共 {len(documents)} 篇")
        except Exception as e:
            print(f"[RAG] 向量索引构建异常: {e}")

    def search(self, query: str, city: Optional[str] = None,
               top_k: int = TOP_K) -> List[Dict]:
        """
        检索相关文档
        """
        if not self.use_vector_db or self.collection is None:
            # 回退到关键词匹配
            results = self.kb.search_by_keyword(query, city=city, top_k=top_k)
            return [{"doc": r[0], "score": r[1], "source": "keyword"} for r in results]

        try:
            # 使用向量检索
            search_kwargs = {
                "query_texts": [query],
                "n_results": top_k * 2,
            }
            # 如果指定城市，添加过滤
            if city:
                search_kwargs["where"] = {"city": city}

            search_result = self.collection.query(**search_kwargs)

            results = []
            if search_result.get("ids"):
                ids = search_result["ids"][0]
                docs = search_result["documents"][0]
                metadatas = search_result["metadatas"][0]
                distances = search_result.get("distances", [[0.0] * len(ids)])[0]

                for i, doc_id in enumerate(ids):
                    # 查找原始文档
                    idx = int(doc_id.split("_")[1]) if "_" in doc_id else i
                    original = self.kb.documents[idx] if idx < len(self.kb.documents) else {
                        "content": docs[i], "title": metadatas[i].get("title", ""),
                        "city": metadatas[i].get("city", ""), "type": metadatas[i].get("type", "")
                    }
                    score = 1.0 - float(distances[i])
                    results.append({
                        "doc": original,
                        "score": score,
                        "source": "vector",
                        "meta": metadatas[i]
                    })

            results.sort(key=lambda x: x["score"], reverse=True)
            return results[:top_k]

        except Exception as e:
            print(f"[RAG] 向量检索异常: {e}，回退到关键词匹配")
            results = self.kb.search_by_keyword(query, city=city, top_k=top_k)
            return [{"doc": r[0], "score": r[1], "source": "keyword"} for r in results]

    def answer_question(self, question: str, city: Optional[str] = None) -> Dict:
        """
        回答用户问题 - 收集相关文档作为上下文
        返回: 包含相关文档列表和上下文文本的字典
        """
        results = self.search(question, city=city, top_k=TOP_K)

        # 构建上下文
        context_parts = []
        for i, r in enumerate(results):
            doc = r["doc"]
            score = r["score"]
            content = doc.get("content", "")
            title = doc.get("title", doc.get("meta", {}).get("name", f"文档{i + 1}"))
            context_parts.append(f"【参考文档 {i + 1} | 相关度: {score:.3f} | {title}】\n{content}")

        context = "\n\n".join(context_parts) if context_parts else "未找到相关文档"

        return {
            "question": question,
            "context": context,
            "results": results,
            "context_parts": context_parts,
        }

    def get_trip_context(self, city: str, days: int) -> Dict:
        """
        获取行程生成所需的上下文信息
        """
        city_info = self.kb.get_city_info(city)
        attractions = self.kb.get_city_attractions(city)

        # 挑选评分较高的景点
        sorted_attractions = sorted(
            attractions,
            key=lambda x: float(x.get("rating", 0)),
            reverse=True
        )

        # 选取适量景点（天数 * 3 + 2）
        pick_count = min(len(sorted_attractions), days * 3 + 2)
        selected = sorted_attractions[:pick_count]

        # 构建上下文
        context = f"""【城市信息】
城市：{city}
省份：{city_info.get('province', '') if city_info else ''}
简介：{city_info.get('description', '') if city_info else ''}
最佳季节：{city_info.get('best_season', '') if city_info else ''}
气候：{city_info.get('climate', '') if city_info else ''}
交通：{city_info.get('transport', '') if city_info else ''}
特色美食：{city_info.get('local_food', '') if city_info else ''}
建议游玩天数：{city_info.get('typical_days', '') if city_info else ''}

【推荐景点列表】
"""
        for i, att in enumerate(selected, 1):
            context += f"""
景点{i}：{att.get('name', '')}
- 类别：{att.get('category', '')}
- 评分：{att.get('rating', '')}
- 门票：{att.get('price', '')}
- 建议时长：{att.get('duration', '')}
- 开放时间：{att.get('opening_hours', '')}
- 地址：{att.get('location', '')}
- 介绍：{att.get('description', '')}
- 亮点：{att.get('highlights', '')}
- 建议：{att.get('tips', '')}
"""

        return {
            "city": city,
            "days": days,
            "city_info": city_info,
            "attractions": selected,
            "context": context,
        }


def init_rag() -> EmbeddingRAG:
    """初始化 RAG 实例"""
    return EmbeddingRAG()


if __name__ == "__main__":
    # 简单测试
    rag = init_rag()
    print("知识库加载完成")
    print(f"支持城市: {list(rag.kb.cities.keys())}")

    # 测试检索
    result = rag.answer_question("黄鹤楼怎么样？", city="武汉")
    print(f"\n问题: {result['question']}")
    print(f"找到 {len(result['results'])} 篇相关文档")
    if result["results"]:
        print(f"最高分: {result['results'][0]['score']:.3f}")
        print(f"来源: {result['results'][0]['source']}")
