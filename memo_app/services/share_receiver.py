"""
手机备忘录 - QQ/微信分享接收服务

──────────────────────────────────────────────
⭐ 实现原理

Android 上接收分享内容的核心机制是 Intent Filter。
当用户在 QQ/微信中点击「分享→备忘录」时，Android 系统
会向所有声明了匹配 Intent Filter 的 Activity 发送
ACTION_SEND Intent，携带文本/链接等内容。

本模块提供两种集成方案：

方案 A: Kivy + Pyjnius（推荐，零 Java 代码）
   - 在 Python 层通过 Pyjnius 动态注册 BroadcastReceiver
   - 或通过 Android Activity 生命周期钩子获取 Intent

方案 B: Android 原生 Java 桥接
   - 编写一个 Java Activity 接收 Intent，转发给 Python

本文件实现方案 A，只需配置 buildozer.spec 即可使用。
──────────────────────────────────────────────

配置步骤（详见 README）:
  1. buildozer.spec 中配置 android.manifest.intent_filters
  2. Kivy 的 on_new_intent 事件自动接收
"""

import logging
import re
from typing import Optional, Callable

logger = logging.getLogger("ShareReceiver")

# ── 模拟数据（用于桌面端开发/测试） ─────────────────────

_SIMULATED_SHARES = [
    {
        "source": "微信",
        "title": "Python 编程入门指南",
        "content": (
            "分享一篇好文章：\n\n"
            "Python 是一种简单易学且功能强大的编程语言，"
            "适合初学者入门。本文从基础语法开始，逐步介绍"
            "函数、类和模块的使用。\n\n"
            "原文链接: https://example.com/python-guide"
        ),
    },
    {
        "source": "QQ",
        "title": "关于周末聚餐的通知",
        "content": (
            "大家注意啦！\n\n"
            "本周六晚上6点在公司附近的川味轩聚餐，"
            "请各位准时参加！地址：科技路88号3楼。\n\n"
            "收到请回复。"
        ),
    },
]

# ── 分享内容处理器 ──────────────────────────────────────

class ShareReceiver:
    """
    分享内容接收器

    在 Android 上通过 Kivy 的 on_new_intent 事件接收。
    在桌面端通过 simulate_share() 模拟测试。
    """

    def __init__(self):
        self._callback: Optional[Callable] = None

    def set_on_share(self, callback: Callable):
        """
        设置分享回调。
        callback 接受参数: (source: str, title: str, content: str)
        """
        self._callback = callback

    def handle_share(self, source: str, text: str,
                     title: Optional[str] = None):
        """
        处理接收到的分享内容。

        参数:
            source: 来源标识 ('QQ', '微信', 'com.tencent.mm', 等)
            text:   分享文本
            title:  可选的标题
        """
        if not text:
            logger.warning("收到空分享内容")
            return

        # 清理文本
        text = text.strip()
        if not text:
            return

        # 解析标题和内容
        from utils import parse_shared_text
        parsed = parse_shared_text(text)
        final_title = title or parsed["title"]
        final_content = parsed["content"] or text

        # 来源名称映射
        source_name = self._friendly_source(source)

        logger.info(
            f"收到来自 {source_name} 的分享: "
            f"标题={final_title[:30]}, "
            f"内容长度={len(final_content)}"
        )

        # 调用回调
        if self._callback:
            self._callback(source_name, final_title, final_content)

    def handle_intent(self, intent_data: dict):
        """
        处理 Android Intent 数据（来自 Kivy on_new_intent）。

        intent_data 典型结构:
        {
            'action': 'android.intent.action.SEND',
            'type': 'text/plain',
            'extras': {
                'android.intent.extra.TEXT': '...',
                'android.intent.extra.SUBJECT': '...',
            }
        }
        """
        action = intent_data.get("action", "")
        if "SEND" not in action:
            return

        extras = intent_data.get("extras", {})
        # 兼容不同版本的 extra key 名称
        text = (extras.get("android.intent.extra.TEXT")
                or extras.get("Intent.EXTRA_TEXT")
                or "")
        subject = (extras.get("android.intent.extra.SUBJECT")
                   or extras.get("Intent.EXTRA_SUBJECT")
                   or "")

        if isinstance(text, bytes):
            text = text.decode("utf-8", errors="replace")

        source = intent_data.get("package", "unknown")
        self.handle_share(source, str(text), str(subject) if subject else None)

    @staticmethod
    def _friendly_source(package: str) -> str:
        """将包名映射为友好名称"""
        mapping = {
            "com.tencent.mm": "微信",
            "com.tencent.mobileqq": "QQ",
            "com.tencent.tim": "QQ (TIM)",
            "com.android.browser": "浏览器",
            "com.chrome.beta": "Chrome",
        }
        return mapping.get(package, package)

    # ── 桌面端模拟测试 ──────────────────────────────────

    def simulate_share(self, index: int = 0):
        """模拟接收分享（用于桌面端测试）"""
        if index < len(_SIMULATED_SHARES):
            data = _SIMULATED_SHARES[index]
            self.handle_share(data["source"], data["content"], data["title"])
        else:
            logger.warning(f"模拟索引 {index} 超出范围 (0-{len(_SIMULATED_SHARES)-1})")


# ── 单例 ──────────────────────────────────────────────────

_global_receiver = ShareReceiver()


def get_share_receiver() -> ShareReceiver:
    return _global_receiver
