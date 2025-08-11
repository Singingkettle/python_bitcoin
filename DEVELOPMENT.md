# 开发环境设置指南

## 环境要求

- Python 3.8 或更高版本
- Git（用于版本控制）
- 推荐使用 PyCharm、VSCode 或 Vim 作为开发环境

## 快速设置

### 1. 创建虚拟环境

```bash
# 进入项目目录
cd python_bitcoin

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Linux/Mac:
source venv/bin/activate

# Windows:
venv\Scripts\activate
```

### 2. 安装依赖

```bash
# 安装项目依赖
pip install -e .

# 安装开发工具
pip install -e ".[dev]"

# 安装GUI依赖（可选）
pip install -e ".[gui]"
```

### 3. 验证安装

```bash
# 运行演示
python demo.py

# 使用命令行工具
pybitcoin version
pybitcoin demo
```

## 开发工具配置

### 代码格式化

```bash
# 格式化代码
black src/ demo.py

# 整理导入
isort src/ demo.py
```

### 类型检查

```bash
# 类型检查
mypy src/
```

### 代码质量检查

```bash
# 代码风格检查
flake8 src/
```

## 项目结构说明

```
python_bitcoin/
├── src/pybitcoin/           # 源代码
│   ├── core/                # 核心比特币逻辑
│   ├── crypto/              # 密码学功能
│   ├── db/                  # 数据库层
│   └── cli.py               # 命令行界面
├── config/                  # 配置文件
│   ├── development.yml      # 开发环境配置
│   └── mainnet.yml          # 主网配置
├── tests/                   # 测试用例（待实现）
├── demo.py                  # 演示脚本
└── pyproject.toml           # 项目配置
```

## 学习建议

### 建议的学习顺序

1. **从演示开始**: 运行 `python demo.py` 了解整体功能
2. **核心数据结构**: 学习 `src/pybitcoin/core/` 中的类
3. **密码学**: 理解 `src/pybitcoin/crypto/` 中的哈希和签名
4. **区块链逻辑**: 深入 `src/pybitcoin/core/blockchain.py`
5. **对比原版**: 与 `../bitcoin-0.1.5/` 中的C++代码对比

### 调试技巧

```bash
# 启用调试模式
pybitcoin --debug demo

# 使用Python调试器
python -m pdb demo.py
```

## 常见问题

### 1. 导入错误
```bash
# 确保已安装项目
pip install -e .

# 检查虚拟环境
which python
```

### 2. 依赖问题
```bash
# 重新安装依赖
pip install --upgrade -e .

# 清理缓存
pip cache purge
```

### 3. 数据库问题
```bash
# 删除数据库文件重新开始
rm demo_bitcoin.db
```

## 扩展开发

如果想要扩展功能：

1. **添加新模块**: 在 `src/pybitcoin/` 下创建新目录
2. **实现测试**: 在 `tests/` 下添加对应测试
3. **更新文档**: 修改 README.md 说明新功能

## 性能优化

- 使用 `cProfile` 进行性能分析
- 考虑使用 `numba` 加速密码学计算
- 优化数据库查询

---

**提示**: 这是学习项目，重点在于理解比特币的工作原理，而非性能优化。