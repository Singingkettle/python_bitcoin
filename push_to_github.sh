#!/bin/bash

# 🚀 一键推送到 GitHub 脚本
# 使用方法：./push_to_github.sh YOUR_GITHUB_USERNAME

set -e

if [ $# -eq 0 ]; then
    echo "❌ 请提供您的 GitHub 用户名"
    echo "使用方法: ./push_to_github.sh YOUR_GITHUB_USERNAME"
    exit 1
fi

GITHUB_USERNAME=$1
REPO_NAME="python-bitcoin-learning"

echo "🚀 开始推送 Python Bitcoin 项目到 GitHub..."
echo "👤 用户名: $GITHUB_USERNAME"
echo "📦 仓库名: $REPO_NAME"
echo ""

# 检查是否在正确目录
if [ ! -f "pyproject.toml" ] || [ ! -d "src/pybitcoin" ]; then
    echo "❌ 请在 python_bitcoin 目录下运行此脚本"
    exit 1
fi

# 初始化 Git 仓库
if [ ! -d ".git" ]; then
    echo "📁 初始化 Git 仓库..."
    git init
    git branch -M main
else
    echo "📁 Git 仓库已存在"
fi

# 配置 Git 用户信息（如果需要）
if ! git config user.name >/dev/null 2>&1; then
    echo "⚙️ 请设置您的 Git 用户信息："
    read -p "请输入您的姓名: " GIT_NAME
    read -p "请输入您的邮箱: " GIT_EMAIL
    git config user.name "$GIT_NAME"
    git config user.email "$GIT_EMAIL"
fi

# 添加所有文件
echo "📦 添加文件到 Git..."
git add .

# 检查状态
echo "📋 Git 状态:"
git status --short

# 创建提交
echo "💾 创建提交..."
git commit -m "Initial commit: Python Bitcoin v0.1.5 learning project

✨ Features:
- Complete Bitcoin core data structures implementation
- Cryptographic functions (SHA256, ECDSA, scripts)
- Blockchain management with UTXO tracking  
- Database layer with SQLAlchemy
- Command-line interface with Click
- Comprehensive documentation and setup scripts

📚 Educational project based on original Bitcoin v0.1.5
⚠️  For learning purposes only, not for production use

🔧 Technical stack:
- Python 3.8+
- Modern software engineering practices  
- Type hints and comprehensive documentation
- Automated setup and configuration"

# 添加远程仓库
REPO_URL="https://github.com/$GITHUB_USERNAME/$REPO_NAME.git"
echo "🔗 添加远程仓库: $REPO_URL"

if git remote get-url origin >/dev/null 2>&1; then
    git remote set-url origin "$REPO_URL"
else
    git remote add origin "$REPO_URL"
fi

echo ""
echo "✅ Git 仓库准备完成!"
echo ""
echo "🌐 接下来请执行以下步骤:"
echo ""
echo "1️⃣ 在浏览器中访问: https://github.com/new"
echo "2️⃣ 创建新仓库:"
echo "   - Repository name: $REPO_NAME" 
echo "   - Description: Python implementation of Bitcoin v0.1.5 for educational purposes"
echo "   - 选择 Public 或 Private"
echo "   - ❌ 不要勾选 README, .gitignore, license (我们已经有了)"
echo ""
echo "3️⃣ 创建仓库后，运行推送命令:"
echo "   git push -u origin main"
echo ""
echo "🔐 如果需要认证:"
echo "   - 使用 GitHub Personal Access Token 替代密码"
echo "   - 或配置 SSH key (推荐)"
echo ""
echo "📖 详细说明请查看: GITHUB_PUSH_GUIDE.md"
echo ""
echo "🎉 准备完成！现在可以推送到 GitHub 了！"