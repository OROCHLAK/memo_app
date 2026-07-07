"""
手机备忘录 - 数据库层
SQLite + 面向对象封装
"""

import sqlite3
import os
import json
from datetime import datetime
from typing import Optional, List, Tuple

DB_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(DB_DIR, "memo_app.db")


class MemoDB:
    """数据库管理器（单例模式）"""
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._conn = None
            cls._instance._init_db()
        return cls._instance

    def _init_db(self):
        self._conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._create_tables()

    def _create_tables(self):
        cur = self._conn.cursor()
        # 分类表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL UNIQUE,
                icon        TEXT    NOT NULL DEFAULT '📁',
                color       TEXT    NOT NULL DEFAULT '#7C4DFF',
                sort_order  INTEGER NOT NULL DEFAULT 0,
                created_at  TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
            )
        """)
        # 备忘录表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS memos (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                title        TEXT    NOT NULL DEFAULT '',
                content      TEXT    NOT NULL DEFAULT '',
                category_id  INTEGER,
                is_important INTEGER NOT NULL DEFAULT 0,
                is_completed INTEGER NOT NULL DEFAULT 0,
                source       TEXT    DEFAULT NULL,
                remind_at    TEXT    DEFAULT NULL,
                remind_done  INTEGER NOT NULL DEFAULT 0,
                created_at   TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                updated_at   TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (category_id) REFERENCES categories(id)
                    ON DELETE SET NULL ON UPDATE CASCADE
            )
        """)
        # 提醒日志表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS reminder_logs (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                memo_id    INTEGER NOT NULL,
                fired_at   TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                status     TEXT    NOT NULL DEFAULT 'fired',
                FOREIGN KEY (memo_id) REFERENCES memos(id) ON DELETE CASCADE
            )
        """)
        self._conn.commit()
        # 插入默认分类
        self._seed_default_categories()

    def _seed_default_categories(self):
        defaults = [
            ("📝 全部", "📝", "#7C4DFF", 0),
            ("💼 工作", "💼", "#2196F3", 1),
            ("📚 学习", "📚", "#4CAF50", 2),
            ("🏠 生活", "🏠", "#FF9800", 3),
            ("⭐ 重要", "⭐", "#F44336", 4),
            ("🎯 待办", "🎯", "#9C27B0", 5),
        ]
        cur = self._conn.cursor()
        cur.execute("SELECT COUNT(*) FROM categories")
        if cur.fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO categories (name, icon, color, sort_order) VALUES (?,?,?,?)",
                defaults,
            )
            self._conn.commit()

    # ── 分类操作 ──────────────────────────────────────────

    def get_categories(self) -> List[sqlite3.Row]:
        cur = self._conn.execute(
            "SELECT * FROM categories ORDER BY sort_order ASC, id ASC"
        )
        return cur.fetchall()

    def add_category(self, name: str, icon: str = "📁",
                     color: str = "#7C4DFF") -> int:
        cur = self._conn.execute(
            "SELECT COALESCE(MAX(sort_order),0)+1 FROM categories"
        )
        sort_order = cur.fetchone()[0]
        cur = self._conn.execute(
            "INSERT INTO categories (name, icon, color, sort_order) VALUES (?,?,?,?)",
            (name, icon, color, sort_order),
        )
        self._conn.commit()
        return cur.lastrowid

    def update_category(self, cat_id: int, **kw):
        sets = ", ".join(f"{k}=?" for k in kw)
        vals = list(kw.values()) + [cat_id]
        self._conn.execute(
            f"UPDATE categories SET {sets} WHERE id=?", vals
        )
        self._conn.commit()

    def delete_category(self, cat_id: int):
        # 将该分类下所有备忘录设为无分类
        self._conn.execute(
            "UPDATE memos SET category_id=NULL WHERE category_id=?", (cat_id,)
        )
        self._conn.execute("DELETE FROM categories WHERE id=?", (cat_id,))
        self._conn.commit()

    # ── 备忘录操作 ────────────────────────────────────────

    def add_memo(self, title: str = "", content: str = "",
                 category_id: Optional[int] = None,
                 is_important: bool = False,
                 source: Optional[str] = None,
                 remind_at: Optional[str] = None) -> int:
        cur = self._conn.execute(
            """INSERT INTO memos
               (title, content, category_id, is_important, source, remind_at)
               VALUES (?,?,?,?,?,?)""",
            (title, content, category_id, int(is_important), source, remind_at),
        )
        self._conn.commit()
        return cur.lastrowid

    def update_memo(self, memo_id: int, **kw):
        kw["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sets = ", ".join(f"{k}=?" for k in kw)
        vals = list(kw.values()) + [memo_id]
        self._conn.execute(
            f"UPDATE memos SET {sets} WHERE id=?", vals
        )
        self._conn.commit()

    def delete_memo(self, memo_id: int):
        self._conn.execute("DELETE FROM memos WHERE id=?", (memo_id,))
        self._conn.commit()

    def get_memo(self, memo_id: int) -> Optional[sqlite3.Row]:
        cur = self._conn.execute(
            """SELECT m.*, c.name as category_name, c.color as category_color, c.icon as category_icon
               FROM memos m
               LEFT JOIN categories c ON m.category_id = c.id
               WHERE m.id=?""",
            (memo_id,),
        )
        return cur.fetchone()

    def get_memos(self, category_id: Optional[int] = None,
                  search: str = "",
                  show_completed: bool = True,
                  order_by: str = "updated_at DESC") -> List[sqlite3.Row]:

        sql = """SELECT m.*, c.name as category_name, c.color as category_color,
                        c.icon as category_icon
                 FROM memos m
                 LEFT JOIN categories c ON m.category_id = c.id
                 WHERE 1=1"""
        params = []

        if category_id is not None and category_id > 1:
            # category_id=1 是"全部"，不走筛选
            sql += " AND m.category_id=?"
            params.append(category_id)

        if not show_completed:
            sql += " AND m.is_completed=0"

        if search:
            sql += " AND (m.title LIKE ? OR m.content LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like])

        allowed_orders = {
            "updated_at DESC", "created_at DESC", "created_at ASC",
            "remind_at ASC", "remind_at DESC", "is_important DESC",
        }
        if order_by not in allowed_orders:
            order_by = "updated_at DESC"
        sql += f" ORDER BY m.is_important DESC, {order_by}"

        cur = self._conn.execute(sql, params)
        return cur.fetchall()

    def toggle_complete(self, memo_id: int) -> bool:
        memo = self.get_memo(memo_id)
        if not memo:
            return False
        new_val = 0 if memo["is_completed"] else 1
        self.update_memo(memo_id, is_completed=new_val)
        return bool(new_val)

    def toggle_important(self, memo_id: int) -> bool:
        memo = self.get_memo(memo_id)
        if not memo:
            return False
        new_val = 0 if memo["is_important"] else 1
        self.update_memo(memo_id, is_important=new_val)
        return bool(new_val)

    # ── 提醒相关 ──────────────────────────────────────────

    def get_pending_reminders(self) -> List[sqlite3.Row]:
        """获取所有待触发的提醒"""
        from datetime import datetime
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        cur = self._conn.execute(
            """SELECT m.*, c.name as category_name, c.color as category_color
               FROM memos m
               LEFT JOIN categories c ON m.category_id = c.id
               WHERE m.remind_at IS NOT NULL
                 AND m.remind_at <= ?
                 AND m.remind_done = 0
                 AND m.is_completed = 0
               ORDER BY m.remind_at ASC""",
            (now,),
        )
        return cur.fetchall()

    def mark_reminder_done(self, memo_id: int):
        self._conn.execute(
            "UPDATE memos SET remind_done=1 WHERE id=?", (memo_id,)
        )
        self._conn.commit()

    def log_reminder_fired(self, memo_id: int):
        self._conn.execute(
            "INSERT INTO reminder_logs (memo_id) VALUES (?)", (memo_id,)
        )
        self._conn.commit()

    # ── 统计 ──────────────────────────────────────────────

    def stats(self) -> dict:
        cur = self._conn.execute("SELECT COUNT(*) FROM memos")
        total = cur.fetchone()[0]
        cur = self._conn.execute("SELECT COUNT(*) FROM memos WHERE is_completed=1")
        done = cur.fetchone()[0]
        cur = self._conn.execute("SELECT COUNT(*) FROM memos WHERE is_important=1")
        important = cur.fetchone()[0]
        cur = self._conn.execute(
            "SELECT COUNT(*) FROM memos WHERE remind_at IS NOT NULL AND remind_done=0"
        )
        pending_reminders = cur.fetchone()[0]
        return {
            "total": total,
            "completed": done,
            "important": important,
            "pending_reminders": pending_reminders,
        }

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None
