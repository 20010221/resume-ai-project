#!/bin/bash

echo "正在停止服务..."
docker-compose down

if [ $? -eq 0 ]; then
    echo "服务已停止"
else
    echo "停止服务失败"
    exit 1
fi
