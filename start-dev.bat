@echo off
echo ========================================
echo   AI招聘管理系统 - 前后端同时启动
echo ========================================
echo.

cd /d "%~dp0"

echo [1/2] 启动后端服务 (端口 8000)...
start "Backend" cmd /k "cd backend && uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

timeout /t 3 /nobreak >nul

echo [2/2] 启动前端服务 (端口 3000)...
start "Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo ========================================
echo   启动完成！
echo   后端 API: http://localhost:8000
echo   前端页面: http://localhost:3000
echo ========================================
echo.
echo 提示：请访问 http://localhost:3000 查看前端页面
echo.
pause
