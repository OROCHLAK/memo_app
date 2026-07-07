"""
手机备忘录 - 主页屏幕
包含分类导航、搜索、备忘录列表、浮动操作按钮
"""

from kivy.metrics import dp
from kivy.clock import Clock
from kivy.properties import (
    ObjectProperty, StringProperty, ListProperty,
    BooleanProperty, NumericProperty,
)
from kivy.lang import Builder

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen

from database import MemoDB
from utils import format_time, time_remaining, truncate


class HomeScreen(MDScreen):
    """应用主屏幕"""

    memos = ListProperty([])
    categories = ListProperty([])
    current_category = NumericProperty(0)
    search_query = StringProperty("")
    show_completed = BooleanProperty(True)
    stats_text = StringProperty("")
    search_visible = BooleanProperty(False)

    def __init__(self, **kw):
        super().__init__(**kw)
        self._db = MemoDB()

    def on_enter(self):
        """每次进入屏幕时刷新"""
        self.load_data()

    def load_data(self):
        """加载分类和备忘录列表"""
        self.categories = [dict(r) for r in self._db.get_categories()]
        self._load_memos()

    def _load_memos(self):
        """根据当前筛选条件加载备忘录"""
        cat_id = self.current_category if self.current_category > 0 else None
        memos_raw = self._db.get_memos(
            category_id=cat_id,
            search=self.search_query,
            show_completed=self.show_completed,
        )
        self.memos = [dict(r) for r in memos_raw]
        self._update_stats()

    def _update_stats(self):
        stats = self._db.stats()
        if stats["total"] == 0:
            self.stats_text = "还没有备忘录，点击 + 创建一条吧 ✨"
        else:
            parts = [f"共 {stats['total']} 条"]
            if stats["completed"] > 0:
                parts.append(f"已完成 {stats['completed']}")
            if stats["pending_reminders"] > 0:
                parts.append(f"待提醒 {stats['pending_reminders']}")
            self.stats_text = " | ".join(parts)

    # ── 分类筛选 ──────────────────────────────────────────

    def build_category_chips(self):
        """生成分类标签（从 categories 属性）"""
        from kivymd.uix.chip import MDChip
        from kivymd.uix.boxlayout import MDBoxLayout

        bar = self.ids.get("category_bar")
        if not bar:
            return
        bar.clear_widgets()

        # "全部" 按钮
        from kivymd.uix.button import MDTextButton
        all_btn = MDTextButton(
            text="📝 全部",
            on_release=lambda x: self.on_category_select(0),
            font_size=dp(14),
        )
        bar.add_widget(all_btn)

        for cat in self.categories:
            if cat["id"] <= 1:
                continue
            btn = MDTextButton(
                text=f"{cat['icon']} {cat['name']}",
                on_release=lambda c=cat: self.on_category_select(c["id"]),
                font_size=dp(14),
            )
            bar.add_widget(btn)

    def on_category_select(self, cat_id: int):
        """选择分类"""
        self.current_category = cat_id
        self._load_memos()

    # ── 搜索 ──────────────────────────────────────────────

    def toggle_search(self):
        """切换搜索栏可见性"""
        self.search_visible = not self.search_visible
        if self.search_visible:
            # 延迟聚焦
            Clock.schedule_once(lambda dt: self._focus_search(), 0.3)
        else:
            self.clear_search()

    def _focus_search(self):
        search_field = self.ids.get("search_field")
        if search_field:
            search_field.focus = True

    def on_search(self, query: str):
        """搜索备忘录"""
        self.search_query = query.strip()
        self._load_memos()

    def clear_search(self):
        """清除搜索"""
        self.search_query = ""
        search_field = self.ids.get("search_field")
        if search_field:
            search_field.text = ""
        self._load_memos()

    # ── 操作 ──────────────────────────────────────────────

    def on_checkbox_active(self, memo_id: int, active: bool):
        """切换完成状态"""
        self._db.toggle_complete(memo_id)
        self._load_memos()

    def on_fab_press(self):
        """点击添加按钮"""
        app = MDApp.get_running_app()
        app.go_to_add()

    def on_memo_click(self, memo_id: int):
        """点击备忘录"""
        app = MDApp.get_running_app()
        app.go_to_detail(memo_id)

    def delete_memo(self, memo_id: int):
        """删除备忘录（带确认）"""
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton

        memo = self._db.get_memo(memo_id)
        if not memo:
            return
        title = memo["title"] or "无标题"

        dialog = MDDialog(
            title="确认删除",
            text=f"确定要删除「{title}」吗？此操作不可撤销。",
            buttons=[
                MDFlatButton(text="取消", on_release=lambda x: dialog.dismiss()),
                MDFlatButton(text="删除", on_release=lambda x: (
                    dialog.dismiss(),
                    self._do_delete(memo_id),
                )),
            ],
        )
        dialog.open()

    def _do_delete(self, memo_id: int):
        self._db.delete_memo(memo_id)
        self._load_memos()

    def toggle_important(self, memo_id: int):
        """切换重要标记"""
        self._db.toggle_important(memo_id)
        self._load_memos()

    def toggle_show_completed(self):
        """切换是否显示已完成"""
        self.show_completed = not self.show_completed
        self._load_memos()

    def refresh_from_share(self):
        """收到分享后刷新"""
        self.load_data()

    def simulate_share_test(self, index: int = 0):
        """模拟分享测试"""
        from services.share_receiver import get_share_receiver
        receiver = get_share_receiver()

        def on_share(source, title, content):
            app = MDApp.get_running_app()
            app.create_memo_from_share(source, title, content)

        receiver.set_on_share(on_share)
        receiver.simulate_share(index)


# ── KV 布局 ──────────────────────────────────────────────

HOME_KV = """
<HomeScreen>:
    md_bg_color: app.theme_cls.bg_light

    BoxLayout:
        orientation: "vertical"

        MDTopAppBar:
            title: "手机备忘录"
            elevation: 2
            md_bg_color: app.theme_cls.primary_color
            specific_text_color: "ffffff"
            left_action_items:
                [["menu", lambda x: app.open_drawer()]]
            right_action_items:
                [["magnify", lambda x: root.toggle_search()],
                 ["dots-vertical", lambda x: app.open_menu(x)]]

        BoxLayout:
            id: search_box
            size_hint_y: None
            height: 0 if not root.search_visible else dp(56)
            opacity: 0 if not root.search_visible else 1
            padding: [dp(8), dp(4)]

            MDTextField:
                id: search_field
                hint_text: "搜索备忘录..."
                mode: "fill"
                on_text: root.on_search(self.text)
                md_bg_color: app.theme_cls.bg_normal

        ScrollView:
            do_scroll_x: True
            do_scroll_y: False
            size_hint_y: None
            height: dp(48)
            bar_width: 0

            MDBoxLayout:
                id: category_bar
                size_hint_x: None
                width: self.minimum_width
                padding: [dp(8), 0]
                spacing: dp(4)
                adaptive_width: True

        MDLabel:
            text: root.stats_text
            size_hint_y: None
            height: dp(32)
            padding: [dp(16), 0]
            font_size: dp(13)
            theme_text_color: "Secondary"

        RecycleView:
            id: memo_list
            viewclass: "MemoCard"
            scroll_type: ["content", "bars"]
            bar_width: dp(4)

            RecycleBoxLayout:
                orientation: "vertical"
                spacing: dp(4)
                padding: dp(8)
                default_size: None, dp(80)
                default_size_hint: 1, None
                size_hint_y: None
                height: self.minimum_height

        Widget:
            size_hint_y: None
            height: dp(72)

    MDFloatingActionButton:
        id: fab
        icon: "plus"
        type: "standard"
        md_bg_color: app.theme_cls.primary_color
        pos_hint: {"center_x": 0.9, "center_y": 0.07}
        on_release: root.on_fab_press()


<MemoCard>:
    size_hint_y: None
    height: dp(80)
    md_bg_color: [1,1,1,0.95] if not root.is_completed else [0.95,0.95,0.95,0.9]

    BoxLayout:
        padding: [dp(12), dp(8)]
        spacing: dp(8)

        MDLabel:
            text: root.category_icon
            size_hint_x: None
            width: dp(32)
            font_size: dp(24)
            valign: "middle"

        BoxLayout:
            orientation: "vertical"
            spacing: dp(2)

            MDLabel:
                text: root.title
                font_size: dp(16)
                bold: True
                strikethrough: root.is_completed
                color:
                    [0.6,0.6,0.6,1] if root.is_completed else [0.1,0.1,0.1,1]

            MDLabel:
                text: root.secondary_text
                font_size: dp(13)
                theme_text_color: "Secondary"

            MDLabel:
                text: root.remind_time
                font_size: dp(11)
                theme_text_color: "Hint"
                opacity: 1 if root.remind_time else 0

        MDCheckbox:
            id: checkbox
            size_hint_x: None
            width: dp(48)
            active: root.is_completed
            on_active: app.root.get_screen("home").on_checkbox_active(root.memo_id, args[1])
"""


# ── 备忘录列表卡片（RecycleView 使用） ──────────────────

from kivymd.uix.card import MDCard
from kivymd.uix.selectioncontrol import MDCheckbox
from kivymd.uix.label import MDLabel
from kivy.uix.boxlayout import BoxLayout


class MemoCard(MDCard):
    """备忘录卡片（供 RecycleView 使用）"""
    memo_id = NumericProperty(0)
    title = StringProperty("")
    secondary_text = StringProperty("")
    category_icon = StringProperty("📝")
    category_color = StringProperty("#7C4DFF")
    remind_time = StringProperty("")
    is_completed = BooleanProperty(False)
    is_important = BooleanProperty(False)
