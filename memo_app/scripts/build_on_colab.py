"""
📱 手机备忘录 - Google Colab 构建脚本
========================================
使用方法:
  1. 打开 https://colab.research.google.com
  2. 新建笔记本
  3. 把下面的代码复制到第一个单元格运行
  4. 等待 20-30 分钟，APK 自动下载

注意: 用 GitHub Actions 更方便（已配好工作流）
"""

COLAB_SCRIPT = r"""
# ============================================================
# 📱 手机备忘录 - APK 构建 (Google Colab)
# ============================================================
# 运行此笔记本将自动构建 Android APK
# 完成后 APK 会出现在左侧文件列表中
# ============================================================

import os
import sys
from IPython.display import clear_output

print("🚀 开始构建 手机备忘录 APK ...")
print("")

# ── 1. 安装系统依赖 ─────────────────────────────────
print("[1/5] 安装系统依赖...")
!apt-get update -qq
!apt-get install -y -qq git zip unzip openjdk-17-jdk \
    autoconf libtool pkg-config zlib1g-dev \
    libncurses5-dev libncursesw5-dev libtinfo5 \
    cmake libffi-dev libssl-dev python3-pip 2>&1 | tail -5

# ── 2. 下载项目 ─────────────────────────────────────
print("[2/5] 下载项目代码...")
# 如果你有 GitHub 仓库，替换为你的地址
!git clone https://github.com/YOUR_USERNAME/memo_app.git 2>/dev/null || \
  echo "⚠️ 请上传项目文件夹到 Colab 或配置正确的 Git 地址"

# 如果使用文件上传方式，把项目文件上传到 Colab 的 memo_app/ 目录
# 然后跳过 git clone 步骤

# ── 3. 安装 Python 依赖 ────────────────────────────
print("[3/5] 安装 Python 依赖...")
!pip install buildozer cython pillow --quiet 2>&1 | tail -3

# ── 4. 配置 Java 环境 ──────────────────────────────
print("[4/5] 配置构建环境...")
os.environ["JAVA_HOME"] = "/usr/lib/jvm/java-17-openjdk-amd64"
os.environ["BUILDOZER_DISABLE_ROOT_CHECK"] = "1"

# ── 5. 构建 APK ────────────────────────────────────
print("[5/5] 开始构建 APK...")
print("   首次构建需要下载 Android SDK/NDK (~1GB)")
print("   预计耗时 15-30 分钟...")
print("")

%cd /content/memo_app
!buildozer android debug 2>&1

# ── 完成 ────────────────────────────────────────────
print("")
print("✅ 构建完成！")
print("")
!ls -lh /content/memo_app/bin/*.apk 2>/dev/null || echo "⚠️ 未找到 APK"

# 如果找到 APK，移动到 /content/ 方便下载
import glob
apks = glob.glob("/content/memo_app/bin/*.apk")
if apks:
    !cp {apks[0]} /content/
    print(f"📱 APK 文件: {os.path.basename(apks[0])}")
    print("   在左侧文件浏览器中找到它，右键下载")
    from google.colab import files
    # files.download(apks[0])  # 取消注释自动下载
"""

if __name__ == "__main__":
    print("将此脚本内容复制到 Google Colab 中运行")
    print("或者直接使用 GitHub Actions (推荐)")
