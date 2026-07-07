# 📱 手机备忘录 App

> Python 编写，基于 KivyMD 的跨平台手机备忘录应用

![Python](https://img.shields.io/badge/Python-3.8+-blue)
![KivyMD](https://img.shields.io/badge/KivyMD-1.1.1+-green)
![Platform](https://img.shields.io/badge/Platform-Android%20%7C%20Windows%20%7C%20macOS%20%7C%20Linux-orange)

---

## ✨ 功能特性

| 功能 | 说明 |
|------|------|
| 📝 **备忘录管理** | 创建、编辑、删除、搜索备忘录 |
| 📂 **事件分类** | 自定义分类（工作/学习/生活/待办等），支持图标和颜色 |
| ⏰ **定时提醒** | 设置提醒时间，到点发送系统通知 |
| 📤 **QQ/微信分享接收** | 从 QQ/微信分享内容直接保存到备忘录 |
| ⭐ **重要标记** | 标记重要事项，置顶显示 |
| ✅ **完成状态** | 标记已完成，支持筛选显示 |
| 🔍 **全文搜索** | 按标题和内容搜索 |
| 📊 **数据统计** | 备忘录总数、完成率、待提醒数量 |
| 💾 **数据导出/导入** | JSON 格式备份和恢复 |

---

## 🚀 快速开始

### 桌面端运行（开发/测试）

```bash
# 1. 进入项目目录
cd memo_app

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行
python main.py
```

> ⚠️ **注意**：首次运行 Kivy 可能需要安装一些系统级依赖，详见 [Kivy 官方安装文档](https://kivy.org/doc/stable/gettingstarted/installation.html)。

### Android 打包（Buildozer）

```bash
# 1. 安装 buildozer（推荐在 Linux 或 WSL2 中）
pip install buildozer

# 2. 初始化（如已提供 buildozer.spec 可跳过）
buildozer init

# 3. 打包 debug APK
buildozer android debug

# 4. APK 文件位于 bin/ 目录
```

> **Windows 用户**：请使用 WSL2（Windows Subsystem for Linux）运行 buildozer。

---

## 📱 接收 QQ/微信分享

### 原理

本 App 通过 Android **Intent Filter** 机制接收分享内容。当用户在 QQ、微信或其他应用中点击「分享」时，Android 系统会将内容发送给所有声明了相应 Intent Filter 的 App。

### 配置（已内置）

在 `buildozer.spec` 中已经配置了：

```ini
android.manifest.intent_filters = \
    --action android.intent.action.SEND \
    --category android.intent.category.DEFAULT \
    --data-type text/*
```

### 使用流程

```
QQ/微信 → 打开文章/消息 → 点击分享
    ↓
选择「手机备忘录」
    ↓
App 自动打开 → 内容已填充 → 调整后保存
```

### 桌面端模拟测试

在桌面端开发时，可以通过侧边菜单的 **「📤 模拟分享测试」** 或首页功能来测试分享接收功能。

---

## 🏗 项目结构

```
memo_app/
├── main.py                       # 应用入口，核心逻辑
├── database.py                   # SQLite 数据库层
├── utils.py                      # 工具函数
├── screens/
│   ├── __init__.py
│   ├── home_screen.py            # 主页（列表+分类+搜索）
│   ├── add_memo_screen.py        # 添加/编辑备忘录
│   ├── detail_screen.py          # 详情查看
│   ├── category_screen.py        # 分类管理
│   └── settings_screen.py        # 设置与统计
├── services/
│   ├── __init__.py
│   ├── reminder.py               # 定时提醒服务
│   └── share_receiver.py         # QQ/微信分享接收
├── assets/                       # 资源文件（图标等）
├── requirements.txt              # Python 依赖
├── buildozer.spec                # Android 打包配置
└── README.md                     # 本文件
```

---

## 🧩 技术架构

```
┌─────────────────────────────────────────────┐
│                KivyMD UI                    │
│  ┌──────┐ ┌────────┐ ┌────────┐ ┌───────┐  │
│  │ Home │ │ AddMemo│ │ Detail │ │Setting│  │
│  └──────┘ └────────┘ └────────┘ └───────┘  │
├─────────────────────────────────────────────┤
│              ScreenManager                  │
├─────────────────────────────────────────────┤
│         ReminderService    ShareReceiver    │
├─────────────────────────────────────────────┤
│              MemoDB (SQLite)                │
├─────────────────────────────────────────────┤
│     Plyer (通知)    Pyjnius (Android)       │
└─────────────────────────────────────────────┘
```

---

## 🎨 界面截图（示意）

```
┌──────────────────────┐
│  📱 手机备忘录        │
├──────────────────────┤
│ [全部][工作][学习]…   │  ← 分类标签
│ 共 12 条 │ 完成 3    │
├──────────────────────┤
│ 📝 买菜的清单      ⬜ │
│ 📚 Python笔记      ⬜ │
│ 💼 项目会议纪要    ✅ │
│ ⭐ 重要事项        ⬜ │
├──────────────────────┤
│                 [+] │  ← 浮动按钮
└──────────────────────┘
```

---

## ⚙️ 配置说明

### 提醒间隔

在 `services/reminder.py` 中调整：

```python
class ReminderService:
    def __init__(self, interval: float = 30.0):  # 30秒检查一次
```

### 主题颜色

在 `main.py` 中调整：

```python
self.theme_cls.primary_palette = "Indigo"   # 主色调
self.theme_cls.theme_style = "Light"        # Light / Dark
```

---

## 🧪 测试与调试

### 模拟分享

侧边菜单 → **「📤 模拟分享测试」** → 自动填充示例分享内容

### 查看日志

```bash
# 桌面端日志直接输出在控制台
python main.py

# Android logcat
adb logcat -s python
```

### 数据重置

设置页 → **「重置所有数据」** → 双击确认

---

## 🔧 常见问题

**Q: 桌面端看不到侧边菜单？**
A: 在桌面端点击窗口左上角的「三」菜单图标或按键盘的 Escape 键。

**Q: Android 收不到 QQ/微信分享？**
A: 确保：
1. 已正确打包（`buildozer android debug`）
2. 安装了最新版本
3. 在 QQ/微信中分享时能看到「手机备忘录」选项

**Q: 提醒不弹出？**
A: 桌面端请保持 App 运行；Android 端已配置前台服务，但仍受厂商后台管理策略影响，建议将 App 加入白名单。

**Q: 数据库文件在哪？**
A: 在 `memo_app/` 目录下的 `memo_app.db`，可使用 SQLite 浏览器查看。

---

## 📄 许可证

本项目仅供学习和个人使用。

---

## 🙏 致谢

- [Kivy](https://kivy.org/) - 开源 Python UI 框架
- [KivyMD](https://kivymd.readthedocs.io/) - Material Design 组件库
- [Plyer](https://plyer.readthedocs.io/) - 跨平台 API 封装
