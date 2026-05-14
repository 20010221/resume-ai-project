@echo off
chcp 65001 >nul
echo ========================================
echo 后端 API 诊断脚本
echo ========================================
echo.

echo [1] 检查后端健康状态...
curl -s http://127.0.0.1:8000/health
echo.
echo.

echo [2] 测试上传记录 API（无 token）...
echo 预期结果: 401 Unauthorized
echo 实际结果:
curl -s -w "\nHTTP状态码: %%{http_code}\n" http://127.0.0.1:8000/api/candidates/upload-records?page=1^&page_size=10
echo.

echo [3] 检查 8000 端口占用情况...
netstat -ano | findstr :8000
echo.

echo ========================================
echo 诊断完成
echo ========================================
echo.
echo 如果返回 422: 后端需要重启
echo 如果返回 401: 后端已使用新代码，请检查前端 token
pause
