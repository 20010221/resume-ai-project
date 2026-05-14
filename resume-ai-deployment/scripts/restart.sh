#!/bin/bash

echo "正在重启服务..."
docker-compose restart

if [ $? -eq 0 ]; then
    echo "服务重启成功"
    echo "访问地址: http://localhost"
else
    echo "服务重启失败"
    exit 1
fi
