@echo off
echo ========================================
echo 古籍整理平台 - 前端启动脚本
echo ========================================
echo.

cd /d "%~dp0frontend"

echo [1/3] 检查 Node.js 环境...
node --version
if errorlevel 1 (
    echo 错误: 未找到 Node.js，请先安装 Node.js 16+
    pause
    exit /b 1
)

echo.
echo [2/3] 安装依赖...
if not exist "node_modules" (
    npm install
)

echo.
echo [3/3] 启动开发服务器...
echo 前端地址: http://localhost:5173
echo.
npm run dev

pause
