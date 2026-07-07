"""
手机备忘录 - 添加/编辑备忘录屏幕
"""

from datetime import datetime
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.properties import (
    ObjectProperty, StringProperty, NumericProperty,
    BooleanProperty, ListProperty,
)
from kivy.uix.scrollview import ScrollView

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.pickers import MDDatePicker, MDTimePicker
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.button import MDFlatButton, MDRectangleFlatButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from database import MemoDB
from utils import parse_remind_time, format_time


class AddMemoScreen(MDScreen):
    """添加/编辑备忘录"""

    memo_id = NumericProperty(0)
    is_edit = BooleanProperty(False)
    selected_category = NumericProperty(0)
    selected_category_name = StringProperty("未分类")
    selected_category_icon = StringProperty("📝")
    selected_category_color = StringProperty("#7C4DFF")
    remind_at = StringProperty("")
    is_important = BooleanProperty(False)
    source_info = StringProperty("")
    categories = ListProperty([])

    def __init__(self, **kw):
        super().__init__(**kw)
        self._db = MemoDB()
        self._category_menu = None
        self._pending_share = None  # (source, title, content)

    def on_enter(self):
        """进入屏幕时初始化"""
        self.categories = [dict(r) for r in self._db.get_categories()
                           if r["id"] > 1]  # 排除"全部"

    def reset(self):
        """重置为新建状态"""
        self.memo_id = 0
        self.is_edit = False
        self.selected_category = 0
        self.selected_category_name = "未分类"
        self.selected_category_icon = "📝"
        self.selected_category_color = "#7C4DFF"
        self.remind_at = ""
        self.is_important = False
        self.source_info = ""
        self.ids.title_input.text = ""
        self.ids.content_input.text = ""
        self._pending_share = None
        self._update_remind_button()

    def load_for_edit(self, memo_id: int):
        """加载已有备忘录进行编辑"""
        memo = self._db.get_memo(memo_id)
        if not memo:
            return

        self.memo_id = memo_id
        self.is_edit = True
        self.ids.title_input.text = memo["title"] or ""
        self.ids.content_input.text = memo["content"] or ""
        self.selected_category = memo["category_id"] or 0
        self.selected_category_name = memo["category_name"] or "未分类"
        self.selected_category_icon = memo["category_icon"] or "📝"
        self.selected_category_color = memo["category_color"] or "#7C4DFF"
        self.remind_at = memo["remind_at"] or ""
        self.is_important = bool(memo["is_important"])
        self.source_info = f"来源: {memo['source']}" if memo.get("source") else ""
        self._update_remind_button()

    def load_from_share(self, source: str, title: str, content: str):
        """从分享内容加载"""
        self.reset()
        self.ids.title_input.text = title
        self.ids.content_input.text = content
        self.source_info = f"来源: {source}"

        # 自动猜测分类
        self._auto_categorize(title + " " + content)

    def _auto_categorize(self, text: str):
        """根据文本内容自动选择分类"""
        text_lower = text.lower()
        keywords = {
            "工作": ["工作", "项目", "会议", "汇报", "报告", "deadline",
                     "任务", "同事", "老板", "客户", "面试", "招聘"],
            "学习": ["学习", "课程", "考试", "笔记", "读书", "阅读",
                     "论文", "作业", "考试", "复习", "知识点", "教程"],
            "生活": ["生活", "购物", "买菜", "洗衣", "打扫", "做饭",
                     "快递", "水电", "物业", "修理", "搬家"],
            "待办": ["待办", "todo", "提醒", "别忘了", "记得", "务必",
                     "必须", "尽快", "赶紧"],
        }
        for cat_name, words in keywords.items():
            if any(w in text_lower for w in words):
                for c in self.categories:
                    if cat_name in c["name"]:
                        self.selected_category = c["id"]
                        self.selected_category_name = c["name"]
                        self.selected_category_icon = c["icon"]
                        self.selected_category_color = c["color"]
                        return

    # ── 分类选择 ──────────────────────────────────────────

    def open_category_menu(self, button):
        """打开分类选择下拉菜单"""
        menu_items = [
            {
                "viewclass": "OneLineListItem",
                "text": f"{c['icon']}  {c['name']}",
                "height": dp(48),
                "on_release": lambda c=c: self._select_category(c),
            }
            for c in self.categories
        ]
        self._category_menu = MDDropdownMenu(
            caller=button,
            items=menu_items,
            width_mult=4,
            max_height=dp(300),
        )
        self._category_menu.open()

    def _select_category(self, cat: dict):
        if self._category_menu:
            self._category_menu.dismiss()
        self.selected_category = cat["id"]
        self.selected_category_name = cat["name"]
        self.selected_category_icon = cat["icon"]
        self.selected_category_color = cat["color"]

    # ── 提醒时间 ──────────────────────────────────────────

    def _update_remind_button(self):
        btn = self.ids.remind_btn
        if self.remind_at:
            btn.text = f"⏰ {format_time(self.remind_at)}  (点击修改)"
            btn.md_bg_color = (1, 0.6, 0, 0.15)
        else:
            btn.text = "🔔 设置提醒"
            btn.md_bg_color = (0, 0, 0, 0.05)

    def open_date_picker(self):
        """打开日期选择器"""
        date_dialog = MDDatePicker(
            title="选择日期",
            min_year=2024,
            max_year=2030,
        )
        date_dialog.bind(on_save=self._on_date_selected)
        date_dialog.open()

    def _on_date_selected(self, instance, value, date_range):
        """日期选择回调"""
        selected_date = value
        # 接着打开时间选择器
        time_dialog = MDTimePicker(
            title="选择时间",
        )
        time_dialog.bind(on_save=lambda inst, time: self._on_time_selected(
            selected_date, time))
        time_dialog.open()

    def _on_time_selected(self, date, time):
        """时间选择回调"""
        dt = datetime(
            date.year, date.month, date.day,
            time.hour, time.minute,
        )
        if dt <= datetime.now():
            self.show_snackbar("⏰ 提醒时间不能早于当前时间")
            return
        self.remind_at = dt.strftime("%Y-%m-%d %H:%M")
        self._update_remind_button()

    def clear_remind_time(self):
        """清除提醒时间"""
        self.remind_at = ""
        self._update_remind_button()

    def quick_remind(self, minutes: int):
        """快捷设置提醒（N分钟后）"""
        from datetime import timedelta
        dt = datetime.now() + timedelta(minutes=minutes)
        self.remind_at = dt.strftime("%Y-%m-%d %H:%M")
        self._update_remind_button()

    # ── 保存 ──────────────────────────────────────────────

    def save_memo(self):
        """保存备忘录"""
        title = self.ids.title_input.text.strip()
        content = self.ids.content_input.text.strip()

        if not title and not content:
            self.show_snackbar("⚠️ 标题和内容不能同时为空")
            return

        if self.is_edit:
            self._db.update_memo(
                self.memo_id,
                title=title,
                content=content,
                category_id=self.selected_category if self.selected_category > 0 else None,
                is_important=int(self.is_important),
                remind_at=self.remind_at if self.remind_at else None,
            )
            msg = "✅ 已更新"
        else:
            self._db.add_memo(
                title=title,
                content=content,
                category_id=self.selected_category if self.selected_category > 0 else None,
                is_important=self.is_important,
                remind_at=self.remind_at if self.remind_at else None,
            )
            msg = "✅ 已保存"

        # 显示保存成功并返回
        app = MDApp.get_running_app()
        app.go_home()
        Clock.schedule_once(lambda dt: app.show_snackbar(msg), 0.3)

    def cancel(self):
        """取消返回"""
        app = MDApp.get_running_app()
        if self.is_edit:
            app.go_home()
        else:
            # 检查是否有未保存内容
            title = self.ids.title_input.text.strip()
            content = self.ids.content_input.text.strip()
            if title or content:
                self._confirm_cancel()
            else:
                app.go_home()

    def _confirm_cancel(self):
        dialog = MDDialog(
            title="放弃编辑？",
            text="当前内容尚未保存，确定要放弃吗？",
            buttons=[
                MDFlatButton(text="继续编辑", on_release=lambda x: dialog.dismiss()),
                MDFlatButton(text="放弃", on_release=lambda x: (
                    dialog.dismiss(),
                    MDApp.get_running_app().go_home(),
                )),
            ],
        )
        dialog.open()

    # ── 快速操作 ──────────────────────────────────────────

    def insert_current_time(self):
        """插入当前时间到内容"""
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        current = self.ids.content_input.text
        self.ids.content_input.text = current + ("" if not current else "\n") + now

    @staticmethod
    def show_snackbar(text: str):
        app = MDApp.get_running_app()
        app.show_snackbar(text)
