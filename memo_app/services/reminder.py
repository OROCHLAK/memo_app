"""
手机备忘录 - 提醒服务
定时检查待触发提醒，弹出通知
"""

import threading
import time
import logging
from datetime import datetime
from typing import Optional

from database import MemoDB

logger = logging.getLogger("MemoReminder")

# ── Android 通知（通过 Plyer） ────────────────────────────

try:
    from plyer import notification as plyer_notification
    HAS_PLYER = True
except ImportError:
    HAS_PLYER = False


def send_notification(title: str, message: str,
                      ticker: str = "📌 备忘录提醒"):
    """发送系统通知"""
    if HAS_PLYER:
        try:
            plyer_notification.notify(
                title=title or ticker,
                message=message,
                app_name="手机备忘录",
                timeout=10,
                ticker=ticker,
            )
        except Exception as e:
            logger.warning(f"通知发送失败: {e}")
    else:
        logger.info(f"[通知] {title}: {message}")


# ── 后台提醒服务 ──────────────────────────────────────────

class ReminderService:
    """
    提醒服务：每 30 秒扫描一次待触发提醒。

    在 Android 上，建议通过 buildozer.spec 的 services 配置
    转为前台服务以延长后台存活时间。
    """

    def __init__(self, interval: float = 30.0):
        self._interval = interval
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._on_remind_callback = None

    def set_on_remind(self, callback):
        """设置提醒触发回调（可用于更新UI）"""
        self._on_remind_callback = callback

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        logger.info("提醒服务已启动")

    def stop(self):
        self._running = False
        logger.info("提醒服务已停止")

    def _loop(self):
        last_check = ""
        while self._running:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            # 每分钟检查一次（避免同一分钟重复触发）
            if now_str != last_check:
                last_check = now_str
                self._check_reminders()
            time.sleep(self._interval)

    def _check_reminders(self):
        try:
            db = MemoDB()
            reminders = db.get_pending_reminders()
            for row in reminders:
                memo_id = row["id"]
                title = row["title"] or "无标题"
                content = row["content"] or ""
                remind_at = row["remind_at"] or ""

                # 发送通知
                msg = content[:100] if content else "到时间啦！"
                if row["category_name"]:
                    msg = f"[{row['category_name']}] {msg}"
                send_notification(
                    title=f"⏰ {title}",
                    message=msg,
                )

                # 标记已触发
                db.mark_reminder_done(memo_id)
                db.log_reminder_fired(memo_id)

                # 回调
                if self._on_remind_callback:
                    try:
                        self._on_remind_callback(memo_id, title, content)
                    except Exception:
                        pass

        except Exception as e:
            logger.error(f"检查提醒时出错: {e}")


# ── 工具函数 ──────────────────────────────────────────────

def check_reminder_conflict(remind_at: str) -> list:
    """检查某个时间点是否有多个提醒"""
    db = MemoDB()
    cur = db._conn.execute(
        """SELECT m.title, m.content, c.name as category_name
           FROM memos m
           LEFT JOIN categories c ON m.category_id = c.id
           WHERE m.remind_at = ? AND m.remind_done = 0""",
        (remind_at,),
    )
    return cur.fetchall()


def reschedule_reminder(memo_id: int, new_time: str) -> bool:
    """重新安排提醒时间"""
    try:
        db = MemoDB()
        dt = datetime.strptime(new_time, "%Y-%m-%d %H:%M")
        if dt <= datetime.now():
            return False
        db.update_memo(memo_id, remind_at=new_time, remind_done=0)
        return True
    except (ValueError, Exception):
        return False


# ── 单例 ──────────────────────────────────────────────────

_global_reminder = ReminderService()


def get_reminder_service() -> ReminderService:
    return _global_reminder
