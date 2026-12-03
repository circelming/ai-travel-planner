"""
SQLite 数据存储模块 - 保存用户行程和问答记录
"""
import json
import os
import sqlite3
import sys
import time
from datetime import datetime
from typing import Dict, List, Optional, Any

sys.path.insert(0, os.path.dirname(__file__))
from config import SQLITE_DB


class Database:
    """SQLite 数据库封装"""

    def __init__(self, db_path: str = SQLITE_DB):
        self.db_path = db_path
        self._init_db()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """初始化数据库表"""
        conn = self._connect()
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trips (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    city TEXT NOT NULL,
                    days INTEGER NOT NULL,
                    travelers TEXT,
                    budget TEXT,
                    trip_data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS qa_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT NOT NULL,
                    answer TEXT,
                    city TEXT,
                    context TEXT,
                    source TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trip_id INTEGER,
                    rating INTEGER,
                    comment TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.execute("CREATE INDEX IF NOT EXISTS idx_trips_city ON trips(city)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_qa_city ON qa_records(city)")

            conn.commit()
        finally:
            conn.close()

    # ---------- 行程相关 ----------
    def save_trip(self, city: str, days: int, trip_data: Dict,
                   travelers: str = "", budget: str = "") -> int:
        """保存行程，返回记录 ID"""
        conn = self._connect()
        try:
            cursor = conn.execute(
                "INSERT INTO trips (city, days, travelers, budget, trip_data) VALUES (?, ?, ?, ?, ?)",
                (city, days, travelers, budget, json.dumps(trip_data, ensure_ascii=False))
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_trip(self, trip_id: int) -> Optional[Dict]:
        """根据 ID 获取行程"""
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM trips WHERE id = ?", (trip_id,)).fetchone()
            if row:
                return {
                    "id": row["id"],
                    "city": row["city"],
                    "days": row["days"],
                    "travelers": row["travelers"],
                    "budget": row["budget"],
                    "trip_data": json.loads(row["trip_data"]),
                    "created_at": row["created_at"],
                }
            return None
        finally:
            conn.close()

    def list_trips(self, limit: int = 20) -> List[Dict]:
        """列出最近的行程"""
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT id, city, days, travelers, budget, created_at FROM trips ORDER BY id DESC LIMIT ?",
                (limit,)
            ).fetchall()
            return [
                {
                    "id": r["id"],
                    "city": r["city"],
                    "days": r["days"],
                    "travelers": r["travelers"],
                    "budget": r["budget"],
                    "created_at": r["created_at"],
                }
                for r in rows
            ]
        finally:
            conn.close()

    def delete_trip(self, trip_id: int) -> bool:
        """删除行程"""
        conn = self._connect()
        try:
            conn.execute("DELETE FROM trips WHERE id = ?", (trip_id,))
            conn.commit()
            return True
        finally:
            conn.close()

    # ---------- 问答记录相关 ----------
    def save_qa(self, question: str, answer: str, city: str = "",
                context: str = "", source: str = "") -> int:
        """保存问答记录"""
        conn = self._connect()
        try:
            cursor = conn.execute(
                "INSERT INTO qa_records (question, answer, city, context, source) VALUES (?, ?, ?, ?, ?)",
                (question, answer, city, context[:2000], source)
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def list_qa(self, city: Optional[str] = None, limit: int = 20) -> List[Dict]:
        """列出问答记录"""
        conn = self._connect()
        try:
            if city:
                rows = conn.execute(
                    "SELECT * FROM qa_records WHERE city = ? ORDER BY id DESC LIMIT ?",
                    (city, limit)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM qa_records ORDER BY id DESC LIMIT ?",
                    (limit,)
                ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # ---------- 统计 ----------
    def get_stats(self) -> Dict:
        """获取统计信息"""
        conn = self._connect()
        try:
            trip_count = conn.execute("SELECT COUNT(*) as cnt FROM trips").fetchone()["cnt"]
            qa_count = conn.execute("SELECT COUNT(*) as cnt FROM qa_records").fetchone()["cnt"]
            city_stats = conn.execute(
                "SELECT city, COUNT(*) as cnt FROM trips GROUP BY city ORDER BY cnt DESC LIMIT 10"
            ).fetchall()
            return {
                "trips_count": trip_count,
                "qa_count": qa_count,
                "city_distribution": [(r["city"], r["cnt"]) for r in city_stats],
            }
        finally:
            conn.close()


def init_db() -> Database:
    """初始化数据库"""
    return Database()


if __name__ == "__main__":
    db = init_db()
    stats = db.get_stats()
    print(f"数据库统计: {stats}")
    print(f"数据库位置: {SQLITE_DB}")
