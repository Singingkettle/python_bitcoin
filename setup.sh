#!/bin/bash

# setup.sh - 项目环境设置脚本

set -e  # 遇到错误时退出

echo "🚀 开始设置 PyBitcoin 学习环境..."

# 检查 Python 版本
python_version=$(python3 --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "❌ Python 版本过低。需要 Python 3.8 或更高版本，当前版本：$python_version"
    exit 1
fi

echo "✅ Python 版本检查通过：$python_version"

# 创建虚拟环境
if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv venv
else
    echo "📦 虚拟环境已存在"
fi

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source venv/bin/activate

# 升级 pip
echo "⬆️ 升级 pip..."
pip install --upgrade pip

# 安装基础依赖
echo "📥 安装项目依赖..."
pip install -e .

# 询问是否安装开发依赖
echo ""
read -p "是否安装开发工具？(y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🛠️ 安装开发依赖..."
    pip install -e ".[dev]"
fi

# 询问是否安装 GUI 依赖
echo ""
read -p "是否安装 GUI 依赖（PyQt6）？(y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🖥️ 安装 GUI 依赖..."
    pip install -e ".[gui]"
fi

# 验证安装
echo ""
echo "🧪 验证安装..."
if python -c "import pybitcoin; print('✅ PyBitcoin 导入成功')" 2>/dev/null; then
    echo "✅ 项目安装成功"
else
    echo "❌ 项目安装失败"
    exit 1
fi

# 运行演示
echo ""
read -p "是否运行演示程序？(Y/n): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Nn]$ ]]; then
    echo "🎬 运行演示程序..."
    python demo.py
fi

echo ""
echo "🎉 环境设置完成！"
echo ""
echo "接下来您可以："
echo "  • 激活环境: source venv/bin/activate"
echo "  • 运行演示: python demo.py"
echo "  • 使用命令行: pybitcoin --help"
echo "  • 查看文档: cat DEVELOPMENT.md"
echo ""
echo "祝您学习愉快！🚀"