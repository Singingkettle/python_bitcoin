# PyBitcoin - Bitcoin v0.1.5 的 Python 实现

这是一个基于中本聪原版比特币 v0.1.5 的 Python 重新实现，专门用于学习比特币的核心原理和算法。

## 🎯 项目目的

这个项目旨在：
- 学习和理解比特币的核心算法和数据结构
- 用现代 Python 技术重新实现经典的比特币代码
- 提供清晰易懂的比特币实现参考
- **仅供个人学习使用，不用于生产环境**

## ✨ 特性

### 已实现功能
- ✅ **核心数据结构**: Block、Transaction、TxIn、TxOut
- ✅ **密码学模块**: SHA256、双重SHA256、RIPEMD160、ECDSA
- ✅ **区块链管理**: 区块验证、链重组、UTXO管理
- ✅ **脚本系统**: 比特币脚本和执行引擎
- ✅ **工作量证明**: POW 算法和难度调整
- ✅ **数据持久化**: SQLAlchemy ORM 数据库支持
- ✅ **命令行工具**: Click CLI 界面

### 待实现功能
- 🚧 **网络通信**: P2P 协议和节点通信
- 🚧 **挖矿功能**: 完整的挖矿引擎
- 🚧 **钱包管理**: 私钥管理和交易构建
- 🚧 **图形界面**: PyQt GUI（可选）

## 🚀 快速开始

### 环境要求

- Python 3.8 或更高版本
- 推荐使用虚拟环境

### 安装

1. **克隆项目**
```bash
cd /path/to/your/bitcoin-projects
```

2. **创建虚拟环境**
```bash
cd python_bitcoin
python -m venv venv

# Linux/Mac
source venv/bin/activate

# Windows
venv\Scripts\activate
```

3. **安装依赖**
```bash
# 基础依赖
pip install -e .

# 开发依赖（可选）
pip install -e ".[dev]"

# GUI 依赖（可选）
pip install -e ".[gui]"
```

### 运行演示

```bash
# 运行完整演示
python demo.py

# 或使用命令行工具
pybitcoin demo
```

### 命令行使用

```bash
# 查看版本信息
pybitcoin version

# 查看帮助
pybitcoin --help

# 运行演示
pybitcoin demo

# 启动节点（功能未完成）
pybitcoin node --port 8333
```

## 📁 项目结构

```
python_bitcoin/
├── src/pybitcoin/           # 主要源代码
│   ├── core/                # 核心数据结构
│   │   ├── blockchain.py    # 区块链核心逻辑
│   │   ├── block.py         # 区块类
│   │   ├── transaction.py   # 交易类
│   │   └── ...
│   ├── crypto/              # 密码学模块
│   │   ├── hash.py          # 哈希函数
│   │   ├── keys.py          # ECDSA 密钥管理
│   │   ├── script.py        # 比特币脚本
│   │   └── ...
│   ├── db/                  # 数据库层
│   └── cli.py               # 命令行接口
├── config/                  # 配置文件
├── demo.py                  # 演示脚本
├── pyproject.toml           # 项目配置
└── README.md                # 本文件
```

## 🔧 开发环境配置

### 代码格式化
```bash
# 格式化代码
black src/
isort src/

# 类型检查
mypy src/
```

### 运行测试
```bash
# 运行测试（当测试实现后）
pytest

# 运行测试并生成覆盖率报告
pytest --cov=pybitcoin
```

## 📖 学习资源

### 核心概念
1. **区块链**: `src/pybitcoin/core/blockchain.py`
2. **工作量证明**: `src/pybitcoin/crypto/hash.py` - `compute_target_from_bits`
3. **交易验证**: `src/pybitcoin/core/transaction.py`
4. **脚本系统**: `src/pybitcoin/crypto/script_executor.py`

### 原版比特币对比
这个实现忠实地遵循了 Bitcoin v0.1.5 的核心算法：
- 相同的常量和参数
- 相同的验证逻辑
- 相同的共识规则

## ⚠️ 重要声明

1. **仅供学习**: 此代码仅用于教育和学习目的
2. **不用于生产**: 不要在生产环境或主网上使用此代码
3. **安全警告**: 代码可能包含安全漏洞，不适合处理真实资金
4. **参考实现**: 这是为了理解比特币原理的参考实现

## 🛠️ 故障排除

### 常见问题

1. **导入错误**: 确保已激活虚拟环境并安装了依赖
2. **数据库错误**: 删除 `demo_bitcoin.db` 文件后重新运行
3. **命令行工具无法使用**: 重新安装项目 `pip install -e .`

### 获取帮助

如果遇到问题：
1. 检查 Python 版本是否 >= 3.8
2. 确认虚拟环境已激活
3. 重新安装依赖：`pip install -e .`

## 📝 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

## 🙏 致谢

- 感谢中本聪创造了比特币
- 基于 Bitcoin v0.1.5 原始代码
- 使用现代 Python 生态系统重新实现

---

**⚠️ 再次提醒**: 此项目仅供学习使用，请勿用于任何生产环境或涉及真实资金的场景。