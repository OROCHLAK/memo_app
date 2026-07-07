"""
手机备忘录 - 详情查看屏幕
"""

from datetime import datetime
from kivy.metrics import dp
from kivy.properties import NumericProperty, StringProperty, BooleanProperty

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton, MDRectangleFlatButton
from kivymd.uix.label import MDLabel

from database import MemoDB
from utils import format_time, time_remaining


class DetailScreen(MDScreen):
    """备忘录详情页"""

    memo_id = NumericProperty(0)
    memo_title = StringProperty("")
    memo_content = StringProperty("")
    memo_category = StringProperty("未分类")
    memo_category_icon = StringProperty("📝")
    memo_category_color = StringProperty("#7C4DFF")
    memo_created = StringProperty("")
    memo_updated = StringProperty("")
    memo_remind = StringProperty("")
    memo_remind_remaining = StringProperty("")
    memo_source = StringProperty("")
    is_important = BooleanProperty(False)
    is_completed = BooleanProperty(False)

    def __init__(self, **kw):
        super().__init__(**kw)
        self._db = MemoDB()

    def load_memo(self, memo_id: int):
        """加载备忘录数据"""
        self.memo_id = memo_id
        memo = self._db.get_memo(memo_id)
        if not memo:
            self._show_not_found()
            return

        self.memo_title = memo["title"] or "无标题"
        self.memo_content = memo["content"] or "(无内容)"
        self.memo_category = memo["category_name"] or "未分类"
        self.memo_category_icon = memo["category_icon"] or "📝"
        self.memo_category_color = memo["category_color"] or "#7C4DFF"
        self.memo_created = format_time(memo["created_at"])
        self.memo_updated = format_time(memo["updated_at"])
        self.memo_remind = format_time(memo["remind_at"]) if memo["remind_at"] else ""
        self.memo_remind_remaining = (
            time_remaining(memo["remind_at"]) if memo["remind_at"] else ""
        )
        self.memo_source = f"来源: {memo['source']}" if memo.get("source") else ""
        self.is_important = bool(memo["is_important"])
        self.is_completed = bool(memo["is_completed"])

    def _show_not_found(self):
        self.memo_title = "⚠️ 备忘录不存在"
        self.memo_content = "该备忘录可能已被删除。"

    # ── 操作 ──────────────────────────────────────────────

    def edit_memo(self):
        """编辑"""
        app = MDApp.get_running_app()
        app.go_to_edit(self.memo_id)

    def delete_memo(self):
        """删除（带确认）"""
        dialog = MDDialog(
            title="确认删除",
            text=f"确定要删除「{self.memo_title}」吗？",
            buttons=[
                MDFlatButton(text="取消", on_release=lambda x: dialog.dismiss()),
                MDFlatButton(text="删除", on_release=lambda x: (
                    dialog.dismiss(),
                    self._do_delete(),
                )),
            ],
        )
        dialog.open()

    def _do_delete(self):
        self._db.delete_memo(self.memo_id)
        app = MDApp.get_running_app()
        app.go_home()
        app.show_snackbar("🗑️ 已删除")

    def toggle_complete(self):
        """切换完成状态"""
        self._db.toggle_complete(self.memo_id)
        self.is_completed = not self.is_completed
        status = "已完成" if self.is_completed else "未完成"
        MDApp.get_running_app().show_snackbar(f"✅ 标记为{status}")

    def toggle_important(self):
        """切换重要"""
        self._db.toggle_important(self.memo_id)
        self.is_important = not self.is_important
        status = "⭐ 已标重要" if self.is_important else "已取消重要"
        MDApp.get_running_app().show_snackbar(status)

    def share_memo(self):
        """分享备忘录内容（调用系统分享）"""
        text = f"{self.memo_title}\n\n{self.memo_content}"
        if self.memo_category:
            text = f"[{self.memo_category}]\n{text}"

        try:
            from plyer import share
            share.share(text, self.memo_title)
        except Exception:
            # 兜底：复制到剪贴板
            try:
                from kivy.core.clipboard import Clipboard
                Clipboard.copy(text)
                MDApp.get_running_app().show_snackbar(
                    "📋 已复制到剪贴板，请手动粘贴分享"
                )
            except Exception:
                MDApp.get_running_app().show_snackbar(
                    "⚠️ 当前环境不支持系统分享"
                )

    def go_back(self):
        """返回"""
        MDApp.get_running_app().go_home()
