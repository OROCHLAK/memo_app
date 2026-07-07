"""
手机备忘录 - 设置与关于屏幕
"""

from kivy.metrics import dp
from kivy.properties import StringProperty, NumericProperty, DictProperty
from kivy.clock import Clock

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.list import OneLineAvatarListItem, TwoLineListItem
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton

from database import MemoDB


class SettingsScreen(MDScreen):
    """设置与统计屏幕"""

    stats = DictProperty({
        "total": 0,
        "completed": 0,
        "important": 0,
        "pending_reminders": 0,
    })
    app_version = StringProperty("1.0.0")
    db_path = StringProperty("")

    def __init__(self, **kw):
        super().__init__(**kw)
        self._db = MemoDB()
        from database import DB_PATH
        self.db_path = DB_PATH

    def on_enter(self):
        self.refresh_stats()

    def refresh_stats(self):
        self.stats = self._db.stats()

    def reset_all_data(self):
        """重置所有数据"""
        dialog = MDDialog(
            title="⚠️ 重置所有数据",
            text=(
                "此操作将删除所有备忘录、分类和提醒记录！\n"
                "数据无法恢复，确定要继续吗？"
            ),
            buttons=[
                MDFlatButton(text="取消", on_release=lambda x: dialog.dismiss()),
                MDFlatButton(
                    text="确认重置",
                    on_release=lambda x: (
                        dialog.dismiss(),
                        self._confirm_reset_2(),
                    ),
                ),
            ],
        )
        dialog.open()

    def _confirm_reset_2(self):
        """二次确认（防止误触）"""
        dialog = MDDialog(
            title="再次确认",
            text="请再次确认：真的要删除所有数据吗？",
            buttons=[
                MDFlatButton(text="不了", on_release=lambda x: dialog.dismiss()),
                MDFlatButton(
                    text="是的，全部删除",
                    on_release=lambda x: (
                        dialog.dismiss(),
                        self._do_reset(),
                    ),
                ),
            ],
        )
        dialog.open()

    def _do_reset(self):
        """执行重置"""
        import os
        from database import DB_PATH
        self._db.close()
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)
        # 重建数据库
        self._db._init_db()
        self.refresh_stats()
        MDApp.get_running_app().show_snackbar("✅ 已重置所有数据")
        MDApp.get_running_app().go_home()

    def export_data(self):
        """导出数据为 JSON（用于备份）"""
        import json
        from datetime import datetime

        try:
            memos_raw = self._db.get_memos()
            categories_raw = self._db.get_categories()

            data = {
                "export_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "app": "手机备忘录",
                "version": self.app_version,
                "categories": [
                    {"id": c["id"], "name": c["name"], "icon": c["icon"],
                     "color": c["color"], "sort_order": c["sort_order"]}
                    for c in categories_raw
                ],
                "memos": [
                    {
                        "id": m["id"],
                        "title": m["title"],
                        "content": m["content"],
                        "category_id": m["category_id"],
                        "is_important": bool(m["is_important"]),
                        "is_completed": bool(m["is_completed"]),
                        "source": m["source"],
                        "remind_at": m["remind_at"],
                        "created_at": m["created_at"],
                        "updated_at": m["updated_at"],
                    }
                    for m in memos_raw
                ],
            }

            # 尝试保存到文件
            import os
            export_dir = os.path.dirname(os.path.abspath(__file__))
            export_path = os.path.join(export_dir, "memo_backup.json")
            with open(export_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            MDApp.get_running_app().show_snackbar(
                f"✅ 已导出到 memo_backup.json"
            )

        except Exception as e:
            MDApp.get_running_app().show_snackbar(f"⚠️ 导出失败: {e}")

    def import_data(self):
        """从 JSON 导入数据"""
        import json
        import os

        export_dir = os.path.dirname(os.path.abspath(__file__))
        import_path = os.path.join(export_dir, "memo_backup.json")

        if not os.path.exists(import_path):
            MDApp.get_running_app().show_snackbar("⚠️ 未找到备份文件")
            return

        dialog = MDDialog(
            title="导入数据",
            text="导入将合并备份数据到现有数据中，确定继续吗？",
            buttons=[
                MDFlatButton(text="取消", on_release=lambda x: dialog.dismiss()),
                MDFlatButton(text="导入", on_release=lambda x: (
                    dialog.dismiss(),
                    self._do_import(import_path),
                )),
            ],
        )
        dialog.open()

    def _do_import(self, path: str):
        import json
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            count = 0
            for memo in data.get("memos", []):
                self._db.add_memo(
                    title=memo.get("title", ""),
                    content=memo.get("content", ""),
                    category_id=memo.get("category_id"),
                    is_important=memo.get("is_important", False),
                    remind_at=memo.get("remind_at"),
                )
                count += 1

            self.refresh_stats()
            MDApp.get_running_app().show_snackbar(
                f"✅ 已导入 {count} 条备忘录"
            )

        except Exception as e:
            MDApp.get_running_app().show_snackbar(f"⚠️ 导入失败: {e}")

    def simulate_share_test(self):
        """模拟分享测试（开发者工具）"""
        from services.share_receiver import get_share_receiver
        receiver = get_share_receiver()

        def on_share(source, title, content):
            app = MDApp.get_running_app()
            app.create_memo_from_share(source, title, content)

        receiver.set_on_share(on_share)
        receiver.simulate_share(0)

    def go_back(self):
        MDApp.get_running_app().go_home()
