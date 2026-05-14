#!/bin/bash
docker-compose up -d
echo "服务已启动！"
echo "访问: http://$(hostname -I | awk '{print $1}'):7252"
