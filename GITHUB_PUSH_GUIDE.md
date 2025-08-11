# 🚀 GitHub 推送指南

这个指南将帮助您将 Python Bitcoin 项目推送到 GitHub。

## 📋 推送前准备

### 1. 确认项目状态
```bash
cd python_bitcoin
ls -la
```

应该看到以下重要文件：
- ✅ `README.md` - 项目说明
- ✅ `pyproject.toml` - 项目配置
- ✅ `demo.py` - 演示脚本
- ✅ `src/pybitcoin/` - 源代码目录
- ✅ `.gitignore` - Git 忽略文件
- ✅ `LICENSE` - 许可证文件

## 🔧 步骤 1: 配置 Git

### 设置用户信息（如果未设置）
```bash
git config --global user.name "您的姓名"
git config --global user.email "您的邮箱@example.com"
```

### 检查当前配置
```bash
git config --list
```

## 📦 步骤 2: 初始化 Git 仓库

```bash
# 进入项目目录
cd python_bitcoin

# 初始化 Git 仓库
git init

# 添加所有文件
git add .

# 检查状态
git status

# 创建第一次提交
git commit -m "Initial commit: Python Bitcoin v0.1.5 learning project

- Implemented core Bitcoin data structures (Block, Transaction, etc.)
- Added cryptographic functions (SHA256, ECDSA, scripts)
- Created blockchain management with UTXO tracking
- Added database layer with SQLAlchemy
- Implemented CLI interface
- Added comprehensive documentation
- Educational project based on original Bitcoin v0.1.5"
```

## 🌐 步骤 3: 创建 GitHub 仓库

1. **登录 GitHub**: 访问 https://github.com
2. **创建新仓库**: 点击右上角的 "+" → "New repository"
3. **设置仓库**:
   - Repository name: `python-bitcoin-learning`
   - Description: `Python implementation of Bitcoin v0.1.5 for educational purposes`
   - 选择 "Public" 或 "Private"
   - **不要**勾选 "Initialize with README"（因为我们已经有了）
   - **不要**添加 .gitignore（我们已经有了）
   - **不要**选择许可证（我们已经有了）

4. **点击** "Create repository"

## 📤 步骤 4: 推送到 GitHub

GitHub 会显示推送命令，类似：

```bash
# 添加远程仓库（替换 YOUR_USERNAME）
git remote add origin https://github.com/YOUR_USERNAME/python-bitcoin-learning.git

# 设置主分支
git branch -M main

# 推送到 GitHub
git push -u origin main
```

## 🔐 步骤 5: 认证选项

### 选项 A: 使用 Personal Access Token (推荐)
1. 在 GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. 生成新的 token，选择 `repo` 权限
3. 推送时用 token 替代密码

### 选项 B: 使用 SSH Key
```bash
# 生成 SSH key
ssh-keygen -t ed25519 -C "your_email@example.com"

# 添加到 SSH agent
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519

# 复制公钥到 GitHub
cat ~/.ssh/id_ed25519.pub
```

然后在 GitHub → Settings → SSH and GPG keys 中添加。

使用 SSH URL:
```bash
git remote set-url origin git@github.com:YOUR_USERNAME/python-bitcoin-learning.git
```

## 📝 步骤 6: 验证推送

```bash
# 检查远程仓库
git remote -v

# 检查分支
git branch -a

# 查看最近提交
git log --oneline -5
```

访问您的 GitHub 仓库页面，确认文件已正确上传。

## 🎯 建议的仓库设置

### Repository Topics (标签)
在 GitHub 仓库页面设置以下标签：
- `bitcoin`
- `cryptocurrency`
- `blockchain`
- `python`
- `educational`
- `learning-project`

### Repository Description
```
Python implementation of Bitcoin v0.1.5 for educational purposes. Based on Satoshi Nakamoto's original code, reimplemented with modern Python practices. 🚀 For learning only, not for production use.
```

### README Badge 建议
在 README.md 顶部添加：
```markdown
![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Purpose](https://img.shields.io/badge/purpose-educational-orange.svg)
```

## 🔄 后续开发工作流

```bash
# 日常开发循环
git add .
git commit -m "描述您的更改"
git push

# 查看更改
git status
git diff

# 查看历史
git log --oneline --graph
```

## ⚠️ 重要注意事项

1. **确保 .gitignore 正确**: 不要推送敏感文件或临时文件
2. **检查文件大小**: GitHub 有文件大小限制
3. **写好 commit message**: 使用清晰的提交信息
4. **定期备份**: 考虑定期推送到 GitHub

## 🆘 常见问题

### 推送失败
```bash
# 如果推送失败，尝试强制推送（谨慎使用）
git push --force-with-lease

# 或者先拉取再推送
git pull --rebase
git push
```

### 忘记添加 .gitignore
```bash
# 移除已跟踪的不需要文件
git rm --cached filename
git commit -m "Remove ignored files"
```

---

**🎉 完成后，您就有了一个专业的 GitHub 仓库来展示您的比特币学习项目！**

记住：这是一个学习项目，请在仓库描述和 README 中明确标注教育用途。