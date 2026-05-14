#!/bin/bash

set -e

echo "=========================================="
echo "  AI招聘管理系统 - 一键安装脚本"
echo "=========================================="

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo "错误: 未安装 Docker"
    echo "请先安装 Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

# 检查 Docker Compose
if ! command -v docker-compose &> /dev/null; then
    echo "错误: 未安装 Docker Compose"
    echo "请先安装 Docker Compose: https://docs.docker.com/compose/install/"
    exit 1
fi

# 检查环境变量文件
if [ ! -f .env ]; then
    echo "创建环境变量配置文件..."
    cp .env.example .env
    echo ""
    echo "请编辑 .env 文件配置数据库和 API 密钥"
    echo "可以使用: nano .env"
    echo "然后重新运行: ./scripts/start.sh"
    exit 1
fi

# 构建并启动
echo "构建 Docker 镜像..."
docker-compose build

echo "启动服务..."
docker-compose up -d

echo ""
echo "=========================================="
echo "  安装完成！"
echo "=========================================="
echo "访问地址: http://服务器IP:7252"
echo ""
echo "常用命令:"
echo "  启动: ./scripts/start.sh"
echo "  停止: ./scripts/stop.sh"
echo "  重启: ./scripts/restart.sh"
echo "  日志: docker-compose logs -f"
echo "=========================================="
