"""
手机备忘录 - 分类管理屏幕
"""

from kivy.metrics import dp
from kivy.properties import ListProperty, StringProperty, NumericProperty

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.list import OneLineAvatarListItem
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton, MDRectangleFlatButton
from kivymd.uix.textfield import MDTextField
from kivymd.uix.boxlayout import MDBoxLayout

from database import MemoDB
from utils import generate_color_from_text


class CategoryItem(OneLineAvatarListItem):
    """分类列表项"""
    cat_id = NumericProperty(0)
    cat_icon = StringProperty("📁")


class CategoryScreen(MDScreen):
    """分类管理屏幕"""

    categories = ListProperty([])

    def __init__(self, **kw):
        super().__init__(**kw)
        self._db = MemoDB()

    def on_enter(self):
        self.load_categories()

    def load_categories(self):
        self.categories = [dict(r) for r in self._db.get_categories()]

    def show_add_dialog(self):
        """弹出添加分类对话框"""
        content = MDBoxLayout(
            orientation="vertical",
            spacing=dp(12),
            size_hint_y=None,
            height=dp(200),
        )
        name_field = MDTextField(hint_text="分类名称")
        icon_field = MDTextField(
            hint_text="图标（如 📁 💼 📚）",
            helper_text="输入一个Emoji作为分类图标",
            helper_text_mode="on_focus",
        )
        content.add_widget(name_field)
        content.add_widget(icon_field)

        dialog = MDDialog(
            title="新建分类",
            type="custom",
            content_cls=content,
            buttons=[
                MDFlatButton(text="取消", on_release=lambda x: dialog.dismiss()),
                MDFlatButton(text="添加", on_release=lambda x: (
                    self._add_category(
                        name_field.text.strip(),
                        icon_field.text.strip() or "📁",
                    ),
                    dialog.dismiss(),
                )),
            ],
        )
        dialog.open()

    def _add_category(self, name: str, icon: str):
        if not name:
            MDApp.get_running_app().show_snackbar("⚠️ 请输入分类名称")
            return
        try:
            color = generate_color_from_text(name)
            self._db.add_category(name, icon, color)
            self.load_categories()
            MDApp.get_running_app().show_snackbar(f"✅ 已添加分类「{name}」")
        except Exception as e:
            if "UNIQUE" in str(e):
                MDApp.get_running_app().show_snackbar("⚠️ 该分类名称已存在")
            else:
                MDApp.get_running_app().show_snackbar(f"⚠️ 添加失败: {e}")

    def show_edit_dialog(self, cat: dict):
        """编辑分类"""
        content = MDBoxLayout(
            orientation="vertical",
            spacing=dp(12),
            size_hint_y=None,
            height=dp(200),
        )
        name_field = MDTextField(
            hint_text="分类名称",
            text=cat["name"],
        )
        icon_field = MDTextField(
            hint_text="图标",
            text=cat["icon"],
        )
        content.add_widget(name_field)
        content.add_widget(icon_field)

        dialog = MDDialog(
            title="编辑分类",
            type="custom",
            content_cls=content,
            buttons=[
                MDFlatButton(text="取消", on_release=lambda x: dialog.dismiss()),
                MDFlatButton(text="保存", on_release=lambda x: (
                    self._edit_category(
                        cat["id"],
                        name_field.text.strip(),
                        icon_field.text.strip() or "📁",
                    ),
                    dialog.dismiss(),
                )),
            ],
        )
        dialog.open()

    def _edit_category(self, cat_id: int, name: str, icon: str):
        if not name:
            MDApp.get_running_app().show_snackbar("⚠️ 分类名称不能为空")
            return
        try:
            self._db.update_category(cat_id, name=name, icon=icon)
            self.load_categories()
            MDApp.get_running_app().show_snackbar("✅ 已更新")
        except Exception as e:
            if "UNIQUE" in str(e):
                MDApp.get_running_app().show_snackbar("⚠️ 该分类名称已存在")
            else:
                MDApp.get_running_app().show_snackbar(f"⚠️ 更新失败: {e}")

    def confirm_delete(self, cat: dict):
        """确认删除分类"""
        if cat["id"] <= 6:
            MDApp.get_running_app().show_snackbar("⚠️ 默认分类不可删除")
            return

        dialog = MDDialog(
            title=f"删除「{cat['name']}」？",
            text=(
                f"该分类下的备忘录将变为「未分类」状态。\n"
                f"此操作不可撤销。"
            ),
            buttons=[
                MDFlatButton(text="取消", on_release=lambda x: dialog.dismiss()),
                MDFlatButton(text="删除", on_release=lambda x: (
                    self._delete_category(cat["id"]),
                    dialog.dismiss(),
                )),
            ],
        )
        dialog.open()

    def _delete_category(self, cat_id: int):
        self._db.delete_category(cat_id)
        self.load_categories()
        MDApp.get_running_app().show_snackbar("🗑️ 已删除分类")

    def go_back(self):
        MDApp.get_running_app().go_home()
