# AI招聘管理系统 - 一键安装包

## 系统要求

- Linux 服务器（Ubuntu 20.04+ / CentOS 8+）
- Docker 20.10+
- Docker Compose 2.0+
- 2GB+ 内存
- 10GB+ 磁盘空间

## 快速安装

### 1. 上传并解压安装包

```bash
# 上传安装包到服务器
scp resume-ai-install.tar.gz root@your-server:/opt/

# SSH 登录服务器
ssh root@your-server

# 解压
cd /opt
tar -xzvf resume-ai-install.tar.gz
cd resume-ai-install
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑配置文件
nano .env
```

根据您的实际情况填写以下配置：
- `SUPABASE_URL` - Supabase 项目地址
- `SUPABASE_ANON_KEY` - Supabase 匿名密钥
- `SUPABASE_SERVICE_ROLE_KEY` - Supabase 服务角色密钥
- `NVIDIA_API_KEY` - NVIDIA API 密钥
- `FEISHU_APP_ID` - 飞书应用 ID
- `FEISHU_APP_SECRET` - 飞书应用密钥
- `JWT_SECRET` - JWT 密钥（请使用随机字符串）
- `SYSTEM_URL` - 系统访问地址，如 `http://服务器IP:7252`

### 3. 安装并启动

```bash
# 添加脚本执行权限
chmod +x scripts/*.sh

# 一键安装（自动构建 Docker 镜像并启动服务）
./scripts/install.sh
```

### 4. 访问系统

安装完成后，通过浏览器访问：
```
http://服务器IP:7252
```

## 常用命令

```bash
# 启动服务
./scripts/start.sh

# 停止服务
./scripts/stop.sh

# 重启服务
./scripts/restart.sh

# 查看日志
docker-compose logs -f

# 查看服务状态
docker-compose ps
```

## 目录结构

```
.
├── docker-compose.yml   # Docker Compose 配置
├── Dockerfile           # 后端构建文件
├── nginx.conf           # Nginx 配置文件
├── .env                 # 环境变量配置（需手动创建）
├── .env.example         # 环境变量模板
├── backend/             # 后端代码
├── frontend/            # 前端静态文件
│   └── dist/
└── scripts/             # 管理脚本
    ├── install.sh       # 安装脚本
    ├── start.sh         # 启动脚本
    ├── stop.sh          # 停止脚本
    └── restart.sh       # 重启脚本
```

## 端口说明

| 服务 | 端口 | 说明 |
|------|------|------|
| 前端 | 7252 | Web 界面访问端口 |
| 后端 API | 8000 | API 服务端口（仅内部访问） |

## 故障排查

### 服务无法启动

```bash
# 查看后端日志
docker-compose logs backend

# 查看前端日志
docker-compose logs frontend
```

### 端口被占用

如果 7252 端口被占用，修改 `docker-compose.yml` 中的端口映射：

```yaml
frontend:
  ports:
    - "你要的端口:80"
```

### 重新构建

```bash
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

## 数据存储

- 简历文件存储在 Docker volume `resume-data` 中
- 数据库使用 Supabase 云数据库

## 安全建议

1. 修改 `JWT_SECRET` 为随机字符串
2. 不要将 `.env` 文件提交到代码仓库
3. 生产环境建议使用 HTTPS
4. 定期更新 Docker 镜像
