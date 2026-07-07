#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
📱 手机备忘录 App
===================
基于 KivyMD 的跨平台备忘录应用，支持：
  - 备忘录增删改查 + 分类管理
  - ⏰ 定时提醒（系统通知）
  - 📤 接收 QQ / 微信分享内容
  - ⭐ 重要标记 / 完成状态
  - 📊 数据统计 / 导出导入
  - 🔍 全文搜索

运行方式:
    python main.py

打包 Android:
    buildozer android debug
"""

import os
import sys
import logging

# ── 日志配置 ──────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(name)s: %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("MemoApp")

# ── Kivy 初始化前配置 ────────────────────────────────────
os.environ["KIVY_NO_ARGS"] = "1"
os.environ["KIVY_LOG_MODE"] = "MIXED"

from kivy.config import Config

# 移动端优化配置
Config.set("kivy", "exit_on_escape", "0")
Config.set("graphics", "minimum_width", "360")
Config.set("graphics", "minimum_height", "640")
Config.set("input", "mouse", "mouse,multitouch_on_demand")

# ── 导入 Kivy / KivyMD ──────────────────────────────────
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.properties import ObjectProperty, StringProperty
from kivy.uix.screenmanager import ScreenManager, SlideTransition
from kivy.utils import platform

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.navigationdrawer import MDNavigationDrawer
from kivymd.uix.list import (
    OneLineAvatarListItem, OneLineIconListItem,
    ImageLeftWidget, IconLeftWidget,
)
from kivymd.uix.snackbar import Snackbar
from kivymd.uix.dialog import MDDialog
from kivymd.theming import ThemeManager
from kivymd.icon_definitions import md_icons

# ── 项目模块导入 ─────────────────────────────────────────
# 确保项目根目录在 sys.path 中
APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from database import MemoDB
from utils import parse_shared_text, format_time
from services.reminder import (
    get_reminder_service, ReminderService, send_notification,
)
from services.share_receiver import get_share_receiver, ShareReceiver


# ── 加载各屏幕的 KV 布局 ─────────────────────────────────

def _load_all_kv():
    """加载所有模块定义的 KV 布局字符串"""
    # 主页
    from screens.home_screen import HOME_KV
    Builder.load_string(HOME_KV)

    # 其他屏幕可以通过类似方式加载
    # 目前各个屏幕的 UI 主要由 Python 代码构建
    # 后续可扩展独立的 .kv 文件


_load_all_kv()


# ── KV 布局字符串（导航抽屉等全局组件） ─────────────────

KV_STRING = """
#:kivy 2.0
#:import SlideTransition kivy.uix.screenmanager.SlideTransition
#:import MDScreen kivymd.uix.screen.MDScreen

<NavContent>:
    ScrollView:
        MDList:
            OneLineIconListItem:
                text: "📋 全部备忘录"
                on_release: app.go_home()
                IconLeftWidget:
                    icon: "note-text"

            OneLineIconListItem:
                text: "📂 分类管理"
                on_release: app.go_to_categories()
                IconLeftWidget:
                    icon: "folder-multiple"

            OneLineIconListItem:
                text: "⭐ 重要事项"
                on_release: app.show_important()
                IconLeftWidget:
                    icon: "star"

            OneLineIconListItem:
                text: "⏰ 待提醒"
                on_release: app.show_pending_reminders()
                IconLeftWidget:
                    icon: "bell-ring"

            Widget:
                size_hint_y: None
                height: dp(16)

            MDDivider:

            OneLineIconListItem:
                text: "📊 统计与设置"
                on_release: app.go_to_settings()
                IconLeftWidget:
                    icon: "cog"

            OneLineIconListItem:
                text: "📤 模拟分享测试"
                on_release: app.simulate_share_test()
                IconLeftWidget:
                    icon: "share-variant"

            OneLineIconListItem:
                text: "ℹ️ 关于"
                on_release: app.show_about()
                IconLeftWidget:
                    icon: "information"

    MDLabel:
        text: "手机备忘录 v1.0.0"
        size_hint_y: None
        height: dp(36)
        padding: [dp(16), 0]
        font_size: dp(12)
        theme_text_color: "Hint"
"""


# ── 导航抽屉内容 ─────────────────────────────────────────

class NavContent(MDNavigationDrawer):
    """侧边导航菜单"""
    pass


# ── 应用主类 ──────────────────────────────────────────────

class MemoApp(MDApp):
    """手机备忘录应用程序"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.theme_cls.primary_palette = "Indigo"
        self.theme_cls.theme_style = "Light"
        self.theme_cls.material_style = "M3"

        self._db = MemoDB()
        self._reminder_service = get_reminder_service()
        self._share_receiver = get_share_receiver()
        self._pending_share = None  # 待处理的分享内容

    def build(self):
        """构建应用 UI"""
        # 加载 KV 字符串
        Builder.load_string(KV_STRING)

        # 创建屏幕管理器
        self.screen_manager = ScreenManager(transition=SlideTransition())

        # 注册各屏幕
        self._register_screens()

        # 设置分享接收回调
        self._share_receiver.set_on_share(self.create_memo_from_share)

        # 设置提醒回调
        self._reminder_service.set_on_remind(self._on_remind_fired)

        # 启动提醒后台服务
        self._reminder_service.start()

        # 如果是 Android，监听新 Intent
        if platform == "android":
            try:
                from android import activity
                activity.bind(on_new_intent=self._on_android_intent)
                self._check_android_intent()
            except ImportError:
                logger.warning("Pyjnius not available, share receiving disabled")

        # 使用 NavigationLayout 包裹 ScreenManager 以支持侧边抽屉
        from kivymd.uix.navigationdrawer import MDNavigationLayout
        from kivymd.uix.navigationdrawer import MDNavigationDrawer

        root_layout = MDNavigationLayout()

        # 屏幕管理器作为主内容
        root_layout.add_widget(self.screen_manager)

        # 导航抽屉
        nav_drawer = MDNavigationDrawer(
            id="nav_drawer",
        )
        nav_content = NavContent()
        nav_drawer.add_widget(nav_content)
        root_layout.add_widget(nav_drawer)

        # 保存引用
        self._root_layout = root_layout
        self._nav_drawer = nav_drawer

        return root_layout

    def _register_screens(self):
        """注册所有屏幕"""
        # 主页
        from screens.home_screen import HomeScreen
        home = HomeScreen(name="home")
        self.screen_manager.add_widget(home)

        # 添加/编辑页
        from screens.add_memo_screen import AddMemoScreen
        add_memo = AddMemoScreen(name="add_memo")
        self.screen_manager.add_widget(add_memo)

        # 详情页
        from screens.detail_screen import DetailScreen
        detail = DetailScreen(name="detail")
        self.screen_manager.add_widget(detail)

        # 分类管理页
        from screens.category_screen import CategoryScreen
        categories = CategoryScreen(name="categories")
        self.screen_manager.add_widget(categories)

        # 设置页
        from screens.settings_screen import SettingsScreen
        settings = SettingsScreen(name="settings")
        self.screen_manager.add_widget(settings)

    # ── 导航方法 ──────────────────────────────────────────

    def go_home(self):
        """回到首页"""
        self.screen_manager.current = "home"
        self.close_drawer()

    def go_to_add(self):
        """前往添加页"""
        screen = self.screen_manager.get_screen("add_memo")
        screen.reset()
        self.screen_manager.current = "add_memo"
        self.close_drawer()

    def go_to_detail(self, memo_id: int):
        """前往详情页"""
        screen = self.screen_manager.get_screen("detail")
        screen.load_memo(memo_id)
        self.screen_manager.current = "detail"
        self.close_drawer()

    def go_to_edit(self, memo_id: int):
        """前往编辑页"""
        screen = self.screen_manager.get_screen("add_memo")
        screen.load_for_edit(memo_id)
        self.screen_manager.current = "add_memo"
        self.close_drawer()

    def go_to_categories(self):
        """前往分类管理"""
        self.screen_manager.current = "categories"
        self.close_drawer()

    def go_to_settings(self):
        """前往设置页"""
        screen = self.screen_manager.get_screen("settings")
        screen.refresh_stats()
        self.screen_manager.current = "settings"
        self.close_drawer()

    # ── 侧边抽屉 ──────────────────────────────────────────

    def open_drawer(self):
        """打开导航抽屉"""
        if hasattr(self, "_nav_drawer"):
            self._nav_drawer.set_state("open")
        elif hasattr(self, "root"):
            for child in self.root.children if hasattr(self, "root") else []:
                if hasattr(child, "toggle_nav_drawer"):
                    child.toggle_nav_drawer()
                    break

    def close_drawer(self):
        """关闭导航抽屉"""
        if hasattr(self, "_nav_drawer"):
            self._nav_drawer.set_state("close")
        elif hasattr(self, "root"):
            for child in self.root.children if hasattr(self, "root") else []:
                if hasattr(child, "close_nav_drawer"):
                    child.close_nav_drawer()
                    break

    def open_menu(self, button):
        """打开右上角菜单"""
        from kivymd.uix.menu import MDDropdownMenu
        menu_items = [
            {
                "text": "显示/隐藏已完成",
                "viewclass": "OneLineListItem",
                "on_release": lambda: (
                    self._toggle_show_completed(),
                    menu.dismiss(),
                ),
            },
            {
                "text": "导出数据",
                "viewclass": "OneLineListItem",
                "on_release": lambda: (
                    self._export_data(),
                    menu.dismiss(),
                ),
            },
            {
                "text": "关于",
                "viewclass": "OneLineListItem",
                "on_release": lambda: (
                    self.show_about(),
                    menu.dismiss(),
                ),
            },
        ]
        menu = MDDropdownMenu(
            caller=button,
            items=menu_items,
            width_mult=4,
        )
        menu.open()

    def _toggle_show_completed(self):
        home = self.screen_manager.get_screen("home")
        home.toggle_show_completed()

    def _export_data(self):
        from screens.settings_screen import SettingsScreen
        screen = self.screen_manager.get_screen("settings")
        screen.export_data()

    # ── 侧边菜单快捷操作 ──────────────────────────────────

    def show_important(self):
        """显示重要事项"""
        home = self.screen_manager.get_screen("home")
        # 通过搜索 "⭐" 或设置特殊筛选
        home.clear_search()
        # 切换到首页，后续可加筛选逻辑
        self.go_home()
        self.show_snackbar("⭐ 重要事项列表（可在首页查看）")

    def show_pending_reminders(self):
        """显示待提醒项"""
        home = self.screen_manager.get_screen("home")
        home.clear_search()
        self.go_home()
        self.show_snackbar("⏰ 带有提醒的备忘录已在列表中")

    def show_about(self):
        """显示关于信息"""
        MDDialog(
            title="📱 手机备忘录",
            text=(
                "版本: 1.0.0\n"
                "框架: KivyMD + SQLite\n\n"
                "功能特点:\n"
                "• 备忘录增删改查\n"
                "• QQ/微信分享接收\n"
                "• 定时提醒通知\n"
                "• 分类与标签管理\n"
                "• 重要事项标记\n"
                "• 数据导出/导入\n\n"
                "📌 使用提示:\n"
                "在QQ/微信中选择「分享→备忘录」\n"
                "即可快速保存内容！"
            ),
            buttons=[
                MDFlatButton(text="知道了", on_release=lambda x: dialog.dismiss()),
            ],
        ).open()

    def simulate_share_test(self):
        """侧边菜单：模拟分享测试"""
        self._share_receiver.simulate_share(0)

    # ── 分享接收 ──────────────────────────────────────────

    def create_memo_from_share(self, source: str, title: str, content: str):
        """
        从分享内容创建备忘录。
        如果用户在添加页，则填充到表单；
        否则直接保存并通知。
        """
        current = self.screen_manager.current

        if current == "add_memo":
            # 如果已经在添加页，填充内容
            screen = self.screen_manager.get_screen("add_memo")
            screen.load_from_share(source, title, content)
            self.show_snackbar(f"📥 已填充来自 {source} 的内容")
        else:
            # 直接保存
            memo_id = self._db.add_memo(
                title=title,
                content=content,
                source=source,
            )
            self.show_snackbar(f"📥 已保存来自 {source} 的分享")
            # 刷新首页
            home = self.screen_manager.get_screen("home")
            home.load_data()

    # ── Android Intent 处理 ─────────────────────────────

    def _on_android_intent(self, intent):
        """Android on_new_intent 回调"""
        try:
            logger.info(f"收到 Android Intent: {intent}")
            self._share_receiver.handle_intent(intent)
        except Exception as e:
            logger.error(f"处理 Intent 失败: {e}")

    def _check_android_intent(self):
        """检查启动时是否携带 Intent"""
        try:
            from android import activity
            intent = activity.get_intent()
            if intent:
                logger.info(f"启动 Intent: {intent}")
                # 延迟处理，等 UI 就绪
                Clock.schedule_once(
                    lambda dt: self._share_receiver.handle_intent(intent), 2
                )
        except Exception as e:
            logger.warning(f"检查启动 Intent 失败: {e}")

    # ── 提醒回调 ──────────────────────────────────────────

    def _on_remind_fired(self, memo_id: int, title: str, content: str):
        """提醒触发时的回调"""
        logger.info(f"提醒触发: memo_id={memo_id}, title={title}")
        # 如果当前在首页，刷新列表
        if self.screen_manager.current == "home":
            home = self.screen_manager.get_screen("home")
            Clock.schedule_once(lambda dt: home.load_data(), 0.5)

    # ── Snackbar 提示 ─────────────────────────────────────

    def show_snackbar(self, text: str, duration: float = 2.5):
        """显示底部提示"""
        try:
            Snackbar(
                text=text,
                snackbar_x="10dp",
                snackbar_y="10dp",
                size_hint_x=0.9,
                bg_color=(0.2, 0.2, 0.2, 0.95),
                duration=duration,
            ).open()
        except Exception:
            logger.info(f"[Snackbar] {text}")

    # ── 应用生命周期 ──────────────────────────────────────

    def on_start(self):
        """应用启动完成"""
        logger.info("📱 手机备忘录 App 已启动")
        # 初始加载数据
        home = self.screen_manager.get_screen("home")
        home.load_data()

    def on_resume(self):
        """应用恢复（Android）"""
        logger.info("App resumed")
        # 检查是否有待处理的分享
        self._check_pending_share()

    def _check_pending_share(self):
        """检查 Android 恢复时是否有待处理的 Intent"""
        if platform == "android":
            try:
                from android import activity
                intent = activity.get_intent()
                if intent:
                    self._share_receiver.handle_intent(intent)
            except Exception:
                pass

    def on_pause(self):
        """应用暂停（Android）"""
        return True  # 允许暂停

    def on_stop(self):
        """应用停止"""
        logger.info("App stopping...")
        self._reminder_service.stop()
        self._db.close()
        logger.info("App stopped")


# ── 入口 ──────────────────────────────────────────────────

if __name__ == "__main__":
    MemoApp().run()
