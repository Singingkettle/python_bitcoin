@echo off
REM setup.bat - Windows 环境设置脚本

echo 🚀 开始设置 PyBitcoin 学习环境...

REM 检查 Python 版本
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Python 未安装或不在 PATH 中
    echo 请先安装 Python 3.8 或更高版本
    pause
    exit /b 1
)

echo ✅ Python 检查通过

REM 创建虚拟环境
if not exist "venv" (
    echo 📦 创建虚拟环境...
    python -m venv venv
) else (
    echo 📦 虚拟环境已存在
)

REM 激活虚拟环境
echo 🔧 激活虚拟环境...
call venv\Scripts\activate.bat

REM 升级 pip
echo ⬆️ 升级 pip...
python -m pip install --upgrade pip

REM 安装基础依赖
echo 📥 安装项目依赖...
pip install -e .

REM 询问是否安装开发依赖
set /p dev_tools="是否安装开发工具？(y/N): "
if /i "%dev_tools%"=="y" (
    echo 🛠️ 安装开发依赖...
    pip install -e ".[dev]"
)

REM 询问是否安装 GUI 依赖
set /p gui_deps="是否安装 GUI 依赖（PyQt6）？(y/N): "
if /i "%gui_deps%"=="y" (
    echo 🖥️ 安装 GUI 依赖...
    pip install -e ".[gui]"
)

REM 验证安装
echo.
echo 🧪 验证安装...
python -c "import pybitcoin; print('✅ PyBitcoin 导入成功')" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo ✅ 项目安装成功
) else (
    echo ❌ 项目安装失败
    pause
    exit /b 1
)

REM 运行演示
echo.
set /p run_demo="是否运行演示程序？(Y/n): "
if /i not "%run_demo%"=="n" (
    echo 🎬 运行演示程序...
    python demo.py
)

echo.
echo 🎉 环境设置完成！
echo.
echo 接下来您可以：
echo   • 激活环境: venv\Scripts\activate.bat
echo   • 运行演示: python demo.py
echo   • 使用命令行: pybitcoin --help
echo   • 查看文档: type DEVELOPMENT.md
echo.
echo 祝您学习愉快！🚀
pause