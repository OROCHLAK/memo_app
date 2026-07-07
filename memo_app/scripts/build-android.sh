#!/bin/bash
# ─────────────────────────────────────────────────────────
# 📱 手机备忘录 - Android APK 一键构建脚本
# 适用于: Ubuntu/Debian Linux 或 WSL2
# ─────────────────────────────────────────────────────────
# 使用方法:
#   chmod +x scripts/build-android.sh
#   ./scripts/build-android.sh
#
# 依赖: Python 3.8+, pip, buildozer
# ─────────────────────────────────────────────────────────

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_DIR"

echo "========================================"
echo " 📱 手机备忘录 - Android APK 构建"
echo "========================================"
echo ""

# ── 1. 检查系统 ──────────────────────────────────────
echo "[1/5] 检查系统环境..."

OS="$(uname -s)"
case "$OS" in
    Linux*)   MACHINE=Linux;;
    Darwin*)  MACHINE=Mac;;
    *)        echo "❌ 不支持的系统: $OS (请使用 Ubuntu/Debian 或 WSL2)"
              exit 1;;
esac
echo "   系统: $MACHINE"

# ── 2. 安装系统依赖 ──────────────────────────────────
echo "[2/5] 安装系统依赖..."

# 检测包管理器
if command -v apt-get &> /dev/null; then
    sudo apt-get update -qq
    sudo apt-get install -y -qq \
        git zip unzip openjdk-17-jdk \
        autoconf libtool pkg-config zlib1g-dev \
        libncurses5-dev libncursesw5-dev libtinfo5 \
        cmake libffi-dev libssl-dev \
        python3-pip python3-setuptools \
        || echo "⚠️ 部分安装失败，继续..."
elif command -v brew &> /dev/null; then
    echo "   macOS 检测到，请确保已安装 Java 17+"
else
    echo "⚠️ 未检测到 apt-get，请手动安装依赖"
fi

# ── 3. 安装 Python 依赖 ─────────────────────────────
echo "[3/5] 安装 Python 依赖..."
pip install --upgrade pip buildozer cython pillow --quiet

# ── 4. 配置 buildozer ───────────────────────────────
echo "[4/5] 检查 buildozer.spec..."
if [ ! -f "buildozer.spec" ]; then
    echo "   创建 buildozer.spec..."
    buildozer init
else
    echo "   buildozer.spec 已存在"
fi

# 确保 Java 环境变量
if [ -z "$JAVA_HOME" ]; then
    # 尝试自动检测 Java
    if command -v java &> /dev/null; then
        JAVA_PATH=$(dirname $(dirname $(readlink -f $(which java))))
        export JAVA_HOME="$JAVA_PATH"
        echo "   自动检测 JAVA_HOME=$JAVA_HOME"
    else
        echo "⚠️ 请安装 JDK 17+: sudo apt install openjdk-17-jdk"
    fi
fi

# ── 5. 构建 APK ─────────────────────────────────────
echo "[5/5] 开始构建 APK..."
echo "   首次构建需要下载 Android SDK/NDK (~1GB)"
echo "   请保持网络畅通，耗时约 15-30 分钟"
echo ""

# 设置环境变量避免权限检查
export BUILDOZER_DISABLE_ROOT_CHECK=1

# 开始构建
buildozer android debug 2>&1

echo ""
echo "========================================"
echo " ✅ 构建完成！"
echo "========================================"
echo ""
echo "APK 文件位置:"
ls -lh "$PROJECT_DIR/bin/"*.apk 2>/dev/null || echo "   (未找到 APK，请检查构建日志)"
echo ""
echo "安装到手机:"
echo "   adb install bin/*.apk"
echo ""
