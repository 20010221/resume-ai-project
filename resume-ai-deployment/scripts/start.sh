#!/bin/bash

echo "正在启动服务..."
docker-compose up -d

if [ $? -eq 0 ]; then
    echo "服务启动成功"
    echo "访问地址: http://localhost"
else
    echo "服务启动失败"
    exit 1
fi
