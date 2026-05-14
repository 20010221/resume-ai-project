#!/bin/bash

echo "======================================"
echo "AI辅助招聘管理系统 - 安装部署脚本"
echo "======================================"
echo ""

if ! command -v docker &> /dev/null; then
    echo "错误: Docker 未安装"
    echo "请先安装 Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "错误: Docker Compose 未安装"
    echo "请先安装 Docker Compose: https://docs.docker.com/compose/install/"
    exit 1
fi

echo "✓ Docker 和 Docker Compose 已安装"
echo ""

if [ ! -f ".env" ]; then
    echo "正在创建 .env 配置文件..."
    cp .env.example .env
    echo ""
    echo "======================================"
    echo "重要提示：请编辑 .env 文件配置以下信息："
    echo "======================================"
    echo "1. SUPABASE_URL - Supabase 项目 URL"
    echo "2. SUPABASE_ANON_KEY - Supabase 匿名密钥"
    echo "3. SUPABASE_SERVICE_ROLE_KEY - Supabase 服务角色密钥"
    echo "4. NVIDIA_API_KEY - NVIDIA API 密钥"
    echo "5. FEISHU_APP_ID - 飞书应用 ID（可选）"
    echo "6. FEISHU_APP_SECRET - 飞书应用密钥（可选）"
    echo "7. FEISHU_CHAT_ID - 飞书群聊 ID（可选）"
    echo "8. SYSTEM_URL - 系统访问地址"
    echo "======================================"
    echo ""
    read -p "配置完成后按回车继续..."
fi

echo ""
echo "======================================"
echo "数据库初始化提示："
echo "======================================"
echo "请在 Supabase SQL Editor 中执行以下 SQL 文件："
echo "1. init_db.sql - 创建基础表结构"
echo "2. supabase_*.sql - 执行迁移脚本（按文件名顺序）"
echo "======================================"
echo ""

echo "正在构建并启动 Docker 容器..."
docker-compose up -d --build

if [ $? -eq 0 ]; then
    echo ""
    echo "======================================"
    echo "部署成功！"
    echo "======================================"
    echo "访问地址: http://localhost"
    echo "API文档: http://localhost/api/docs"
    echo ""
    echo "常用命令："
    echo "  查看日志: docker-compose logs -f"
    echo "  停止服务: ./scripts/stop.sh"
    echo "  重启服务: ./scripts/restart.sh"
    echo "======================================"
else
    echo ""
    echo "部署失败，请检查错误信息"
    exit 1
fi
