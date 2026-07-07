"""
手机备忘录 - 工具函数
"""

import re
import hashlib
from datetime import datetime, timedelta
from typing import Optional


# ── 时间工具 ──────────────────────────────────────────────

def parse_remind_time(text: str) -> Optional[str]:
    """
    从文本中解析提醒时间，返回 "YYYY-MM-DD HH:MM" 格式或 None。
    支持格式:
      - 今天 14:30 / 明天 09:00
      - 2025-12-31 18:00
      - 12月25日 10:00
      - 后天 08:00 / 下周 一 09:30
    """
    now = datetime.now()
    text = text.strip()

    # 完整日期时间: 2025-12-31 18:00
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})\s+(\d{1,2}):(\d{2})", text)
    if m:
        try:
            dt = datetime(int(m[1]), int(m[2]), int(m[3]),
                          int(m[4]), int(m[5]))
            if dt > now:
                return dt.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            pass

    # 月日时间: 12月25日 10:00
    m = re.search(r"(\d{1,2})月(\d{1,2})[日号]\s*(\d{1,2}):(\d{2})", text)
    if m:
        try:
            month, day, hour, minute = int(m[1]), int(m[2]), int(m[3]), int(m[4])
            year = now.year
            dt = datetime(year, month, day, hour, minute)
            if dt <= now:
                dt = datetime(year + 1, month, day, hour, minute)
            return dt.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            pass

    # 今天/明天/后天 + 时间
    day_map = {"今天": 0, "明天": 1, "后天": 2}
    for keyword, offset in day_map.items():
        if keyword in text:
            m = re.search(r"(\d{1,2}):(\d{2})", text)
            if m:
                dt = (now + timedelta(days=offset)).replace(
                    hour=int(m[1]), minute=int(m[2]), second=0, microsecond=0
                )
                if dt > now:
                    return dt.strftime("%Y-%m-%d %H:%M")

    # 仅时间 (默认今天)
    m = re.search(r"^(\d{1,2}):(\d{2})$", text)
    if m:
        dt = now.replace(hour=int(m[1]), minute=int(m[2]), second=0, microsecond=0)
        if dt > now:
            return dt.strftime("%Y-%m-%d %H:%M")

    return None


def format_time(dt_str: Optional[str]) -> str:
    """将数据库时间字符串格式化为友好显示"""
    if not dt_str:
        return ""
    try:
        dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        try:
            dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
        except ValueError:
            return dt_str

    now = datetime.now()
    if dt.date() == now.date():
        return f"今天 {dt.strftime('%H:%M')}"
    tomorrow = now + timedelta(days=1)
    if dt.date() == tomorrow.date():
        return f"明天 {dt.strftime('%H:%M')}"
    if dt.year == now.year:
        return dt.strftime("%m月%d日 %H:%M")
    return dt.strftime("%Y-%m-%d %H:%M")


def time_remaining(dt_str: str) -> str:
    """计算距提醒时间的剩余时间描述"""
    try:
        dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
    except ValueError:
        try:
            dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return ""
    now = datetime.now()
    if dt <= now:
        return "已过期"
    diff = dt - now
    days = diff.days
    hours = diff.seconds // 3600
    minutes = (diff.seconds % 3600) // 60
    if days > 0:
        return f"剩余 {days}天{hours}小时"
    if hours > 0:
        return f"剩余 {hours}小时{minutes}分钟"
    return f"剩余 {minutes}分钟"


# ── 文本工具 ──────────────────────────────────────────────

def strip_html(text: str) -> str:
    """去除 HTML 标签"""
    return re.sub(r"<[^>]+>", "", text)


def truncate(text: str, max_len: int = 50, suffix: str = "...") -> str:
    """截断文本"""
    if len(text) <= max_len:
        return text
    return text[:max_len].rstrip() + suffix


def extract_keywords(text: str, top_n: int = 5) -> list:
    """简单关键词提取（按词频）"""
    words = re.findall(r"[\w\u4e00-\u9fff]+", text)
    freq = {}
    for w in words:
        if len(w) > 1:
            freq[w] = freq.get(w, 0) + 1
    sorted_words = sorted(freq.items(), key=lambda x: -x[1])
    return [w for w, _ in sorted_words[:top_n]]


# ── 颜色工具 ──────────────────────────────────────────────

CATEGORY_COLORS = {
    "📝": "#7C4DFF",
    "💼": "#2196F3",
    "📚": "#4CAF50",
    "🏠": "#FF9800",
    "⭐": "#F44336",
    "🎯": "#9C27B0",
    "📁": "#607D8B",
}


def hex_to_rgba(hex_color: str, alpha: float = 1.0) -> str:
    """#RRGGBB → rgba(R,G,B,A)"""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


# ── 分享内容解析 ──────────────────────────────────────────

def parse_shared_text(text: str) -> dict:
    """
    解析从QQ/微信分享来的文本，尝试分离标题和内容。
    返回: {"title": str, "content": str}
    """
    text = text.strip()
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    if not lines:
        return {"title": "", "content": ""}

    # 如果只有一行，整行作为内容
    if len(lines) == 1:
        return {"title": lines[0][:30], "content": lines[0]}

    # 第一行作为标题，其余作为内容（如果标题不太长）
    title = lines[0]
    content = "\n".join(lines[1:])

    if len(title) > 50:
        # 第一行太长，取前半段作为标题
        title = title[:50]
        content = "\n".join(lines)

    return {"title": title, "content": content}


# ── 通用工具 ──────────────────────────────────────────────

def memo_id_from_text(text: str) -> Optional[int]:
    """从文本中提取备忘录 ID (用于通知点击)"""
    m = re.search(r"memo_(\d+)", text)
    return int(m[1]) if m else None


def generate_color_from_text(text: str) -> str:
    """根据文本生成一个稳定的颜色"""
    hash_val = int(hashlib.md5(text.encode()).hexdigest()[:6], 16)
    colors = [
        "#F44336", "#E91E63", "#9C27B0", "#673AB7",
        "#3F51B5", "#2196F3", "#009688", "#4CAF50",
        "#FF9800", "#FF5722", "#795548", "#607D8B",
    ]
    return colors[hash_val % len(colors)]


def deduplicate_lines(text: str) -> str:
    """去除重复行"""
    seen = set()
    lines = []
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped and stripped not in seen:
            seen.add(stripped)
            lines.append(line)
    return "\n".join(lines)
