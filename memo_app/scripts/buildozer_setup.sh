#!/bin/bash
# ─────────────────────────────────────────────────────────
# 📱 手机备忘录 - WSL 内部构建脚本
# 此脚本在 WSL 内部运行
# ─────────────────────────────────────────────────────────
# 使用方法:
#   wsl --distribution Ubuntu --exec ./scripts/buildozer_setup.sh
# 或进入 WSL 后:
#   cd /mnt/c/Users/Administrator/ZCodeProject/memo_app
#   bash scripts/buildozer_setup.sh
# ─────────────────────────────────────────────────────────

set -e

echo "========================================"
echo " 📱 手机备忘录 - WSL 构建环境设置 & 编译"
echo "========================================"
echo ""

PROJECT_DIR="/mnt/c/Users/Administrator/ZCodeProject/memo_app"
cd "$PROJECT_DIR"

# ── 1. 更新系统 ──────────────────────────────────────
echo "[1/6] 更新系统包..."
apt-get update -qq
apt-get upgrade -y -qq

# ── 2. 安装系统依赖 ──────────────────────────────────
echo "[2/6] 安装构建依赖..."
apt-get install -y -qq \
    git zip unzip openjdk-17-jdk \
    autoconf libtool pkg-config zlib1g-dev \
    libncurses5-dev libncursesw5-dev libtinfo5 \
    cmake libffi-dev libssl-dev \
    python3-pip python3-setuptools python3-dev \
    curl wget

# 设置 JAVA_HOME
JAVA_PATH=$(dirname $(dirname $(readlink -f $(which java))))
export JAVA_HOME="$JAVA_PATH"
echo "JAVA_HOME=$JAVA_HOME"

# ── 3. 安装 Python 包 ──────────────────────────────
echo "[3/6] 安装 Python 构建工具..."
pip3 install --upgrade pip setuptools wheel --quiet
pip3 install --upgrade buildozer cython pillow --quiet

# ── 4. 验证配置 ──────────────────────────────────────
echo "[4/6] 验证构建配置..."
python3 --version
java -version 2>&1 | head -1
pip3 list 2>/dev/null | grep -i buildozer

# ── 5. 检查 buildozer.spec ─────────────────────────
echo "[5/6] 检查项目配置..."
if [ ! -f "buildozer.spec" ]; then
    echo "   创建 buildozer.spec..."
    buildozer init
else
    echo "   buildozer.spec  ✓"
fi

# ── 6. 构建 APK ─────────────────────────────────────
echo ""
echo "[6/6] 🚀 开始构建 APK..."
echo "   首次构建需要下载 Android SDK/NDK (~1GB)"
echo "   预计耗时 20-40 分钟"
echo ""

export BUILDOZER_DISABLE_ROOT_CHECK=1
buildozer android debug 2>&1

# ── 完成 ────────────────────────────────────────────
echo ""
echo "========================================"
echo " ✅ 构建完成！"
echo "========================================"
echo ""
echo "APK 文件位置:"
ls -lh "$PROJECT_DIR/bin/"*.apk 2>/dev/null || echo "   (未找到 APK)"
echo ""
echo "从 Windows 访问 APK:"
echo "   C:\\Users\\Administrator\\ZCodeProject\\memo_app\\bin\\"
echo ""
echo "安装到手机:"
echo "   adb install bin/memoapp-*.apk"
