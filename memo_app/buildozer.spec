# ─────────────────────────────────────────────────────────
# 📱 手机备忘录 App - Buildozer 构建配置
# ─────────────────────────────────────────────────────────
# 打包 Android APK:
#   1. 安装 buildozer: pip install buildozer
#   2. 运行: buildozer android debug
#   3. APK 生成在 bin/ 目录
# ─────────────────────────────────────────────────────────

[app]

# 应用标识
title = 手机备忘录
package.name = memoapp
package.domain = com.memoapp

# 源码入口
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,otf,txt,db

# 版本号
version = 1.0.0

# 打包需求
requirements = python3,kivy>=2.1.0,kivymd>=1.1.1,plyer>=2.1.0

# python-for-android 分支（国内 Gitee 镜像为 develop）
p4a.branch = master
# 使用本地 python-for-android（避免从 GitHub 克隆）
p4a.source_dir = /mnt/d/memo_build/p4a

# 权限声明
android.permissions = \
    INTERNET, \
    RECEIVE_BOOT_COMPLETED, \
    VIBRATE, \
    POST_NOTIFICATIONS, \
    SCHEDULE_EXACT_ALARM, \
    USE_EXACT_ALARM, \
    WAKE_LOCK

# ── ⭐ 核心: QQ/微信分享接收 ────────────────────────────
# 声明 Intent Filter 以接收来自 QQ、微信、浏览器等
# 应用的文本分享 (ACTION_SEND)
android.manifest.intent_filters = \
    --action android.intent.action.SEND \
    --category android.intent.category.DEFAULT \
    --data-type text/*, \
    \
    --action android.intent.action.SEND \
    --category android.intent.category.DEFAULT \
    --data-type image/*, \
    \
    --action android.intent.action.SEND_MULTIPLE \
    --category android.intent.category.DEFAULT \
    --data-type */*

# Android API 目标
android.api = 33
android.minapi = 21
android.sdk = 33
android.ndk = 25b
android.ndk_path =
android.sdk_path =

# 应用图标（替换为实际图标路径）
# android.icon = %(source.dir)s/assets/icon.png
# android.presplash_color = #7C4DFF

# 签名配置
android.allow_backup = True
android.keystore =

# ── 后台服务配置 ────────────────────────────────────────
# 提醒服务作为前台服务运行（延长后台存活时间）
android.foreground = 1
android.foreground_service = 1
android.notification_service_name = ReminderService
android.notification_channel_name = 备忘录提醒
android.notification_channel_desc = 接收备忘录定时提醒通知

# 语言 & 架构
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

# ── 桌面端测试 ──────────────────────────────────────────
# Windows/Mac/Linux 下直接 python main.py 运行即可
# 不需要额外配置

[buildozer]
log_level = 2
warn_on_root = 1

# 构建输出目录
bin_dir = ./bin
# 构建缓存目录
build_dir = ./.buildozer

[modules]
# 不需要额外模块

# ⚠️ 注意事项:
# 1. buildozer 仅 Linux 原生支持，Windows 用户请使用 WSL2
# 2. 首次构建需下载 Android SDK/NDK，请保持网络畅通
# 3. 具体 Android 版本号请根据本地已安装的 SDK 调整
# 4. 如需支持 Android 14+ (API 34)，将 android.api 改为 34
