# Linux 虚拟机数据库部署指南

本指南帮助你将简历 AI 招聘系统部署到 Linux 虚拟机上，使用 PostgreSQL + MinIO 替代云端 Supabase。

---

## 目录

1. [方案概述](#方案概述)
2. [环境要求](#环境要求)
3. [方案一：PostgreSQL + MinIO（推荐）](#方案一postgresql--minio推荐)
4. [方案二：PostgreSQL + 本地存储](#方案二postgresql--本地存储)
5. [项目配置修改](#项目配置修改)
6. [数据迁移](#数据迁移)
7. [验证部署](#验证部署)
8. [常见问题](#常见问题)

---

## 方案概述

| 方案 | 数据库 | 文件存储 | 优点 | 缺点 |
|------|--------|----------|------|------|
| **方案一** | PostgreSQL | MinIO (S3兼容) | 与现有代码完全兼容，支持大文件 | 需要额外部署 MinIO |
| **方案二** | PostgreSQL | 本地文件系统 + Nginx | 配置简单，资源占用少 | 需要修改存储适配器代码 |

---

## 环境要求

### 硬件要求

| 资源 | 最低配置 | 推荐配置 |
|------|----------|----------|
| CPU | 2 核 | 4 核+ |
| 内存 | 4 GB | 8 GB+ |
| 磁盘 | 50 GB | 100 GB+ (考虑简历和视频存储) |
| 系统 | Ubuntu 20.04+ / CentOS 8+ | Ubuntu 22.04 LTS |

### 软件要求

- Docker 20.10+ (推荐方案一)
- 或仅 PostgreSQL 15+ (方案二)
- Nginx (用于静态文件服务)

---

## 方案一：PostgreSQL + MinIO（推荐）

### 步骤 1：安装 Docker

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y ca-certificates curl gnupg lsb-release

# 添加 Docker GPG 密钥
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# 添加 Docker 仓库
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# 安装 Docker
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# 启动 Docker
sudo systemctl start docker
sudo systemctl enable docker

# 添加当前用户到 docker 组（无需 sudo 运行 docker）
sudo usermod -aG docker $USER
newgrp docker
```

### 步骤 2：创建 docker-compose.yml

创建 `/opt/resume-ai/docker-compose.yml`：

```yaml
version: '3.8'

services:
  # PostgreSQL 数据库
  postgres:
    image: postgres:15-alpine
    container_name: resume-ai-postgres
    environment:
      POSTGRES_DB: postgres
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-your_secure_password_here}
      PGDATA: /var/lib/postgresql/data/pgdata
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  # MinIO 对象存储（用于简历和视频）
  minio:
    image: minio/minio:latest
    container_name: resume-ai-minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: ${MINIO_ROOT_USER:-minioadmin}
      MINIO_ROOT_PASSWORD: ${MINIO_ROOT_PASSWORD:-minioadmin123}
    volumes:
      - minio_data:/data
    ports:
      - "9000:9000"   # API 端口
      - "9001:9001"   # Console 端口
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "mc", "ready", "local"]
      interval: 30s
      timeout: 20s
      retries: 3

  # MinIO Client（用于创建 bucket）
  minio-init:
    image: minio/mc:latest
    container_name: resume-ai-minio-init
    depends_on:
      minio:
        condition: service_healthy
    entrypoint: >
      /bin/sh -c "
      mc alias set myminio http://minio:9000 $${MINIO_ROOT_USER} $${MINIO_ROOT_PASSWORD};
      mc mb myminio/resumes --ignore-existing;
      mc anonymous set download myminio/resumes;
      mc policy set download myminio/resumes;
      echo 'Bucket created successfully';
      exit 0;
      "
    environment:
      MINIO_ROOT_USER: ${MINIO_ROOT_USER:-minioadmin}
      MINIO_ROOT_PASSWORD: ${MINIO_ROOT_PASSWORD:-minioadmin123}

volumes:
  postgres_data:
    driver: local
  minio_data:
    driver: local
```

### 步骤 3：创建环境变量文件

创建 `/opt/resume-ai/.env`：

```env
# PostgreSQL 配置
POSTGRES_PASSWORD=your_very_secure_password_here

# MinIO 配置
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin123

# 应用配置
STORAGE_BACKEND=local  # 我们将使用本地模式兼容
RESUME_STORAGE_PATH=/app/data/resumes
```

### 步骤 4：启动服务

```bash
# 创建目录
sudo mkdir -p /opt/resume-ai
sudo mkdir -p /opt/resume-ai/data/resumes

# 复制配置文件
sudo cp docker-compose.yml /opt/resume-ai/
sudo cp .env /opt/resume-ai/

# 设置权限
sudo chown -R 1000:1000 /opt/resume-ai/data

# 启动服务
cd /opt/resume-ai
docker compose up -d

# 查看服务状态
docker compose ps

# 查看日志
docker compose logs -f
```

### 步骤 5：初始化数据库

等待 PostgreSQL 启动完成后，执行初始化 SQL：

```bash
# 连接到 PostgreSQL
docker exec -it resume-ai-postgres psql -U postgres -d postgres

# 在 psql 中执行以下命令创建数据库
CREATE DATABASE resume_ai;
\c resume_ai

# 然后退出
\q
```

将 `init_db.sql` 文件内容复制到数据库中执行（参考项目中的 `init_db.sql`）。

### 步骤 6：访问 MinIO Console

1. 打开浏览器访问：`http://your-server-ip:9001`
2. 使用设置的 `MINIO_ROOT_USER` 和 `MINIO_ROOT_PASSWORD` 登录
3. 确认 `resumes` bucket 已创建

---

## 方案二：PostgreSQL + 本地存储

如果不想部署 MinIO，可以使用简化的本地存储方案。

### 步骤 1：安装 PostgreSQL

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y postgresql postgresql-contrib

# CentOS/RHEL
sudo yum install -y postgresql-server postgresql-contrib
sudo postgresql-setup --initdb
sudo systemctl enable postgresql
sudo systemctl start postgresql
```

### 步骤 2：配置 PostgreSQL

```bash
# 切换到 postgres 用户
sudo -u postgres psql

# 创建数据库
CREATE DATABASE resume_ai;

# 创建用户（可选，用于增强安全性）
CREATE USER resume_ai_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE resume_ai TO resume_ai_user;

# 退出
\q

# 修改 pg_hba.conf 允许远程连接（如果需要）
sudo nano /etc/postgresql/15/main/pg_hba.conf
# 添加：host    all     all     0.0.0.0/0     md5

# 修改 postgresql.conf 监听所有地址
sudo nano /etc/postgresql/15/main/postgresql.conf
# 找到 listen_addresses，修改为：listen_addresses = '*'

# 重启服务
sudo systemctl restart postgresql
```

### 步骤 3：配置防火墙

```bash
# Ubuntu (ufw)
sudo ufw allow 5432/tcp
sudo ufw allow 80/tcp
sudo ufw allow 9000/tcp
sudo ufw allow 9001/tcp

# CentOS (firewalld)
sudo firewall-cmd --permanent --add-port=5432/tcp
sudo firewall-cmd --permanent --add-port=80/tcp
sudo firewall-cmd --permanent --add-port=9000/tcp
sudo firewall-cmd --permanent --add-port=9001/tcp
sudo firewall-cmd --reload
```

---

## 项目配置修改

### 修改 .env 文件

将项目根目录的 `.env` 文件修改为：

```env
# ============================================
# 数据库配置（PostgreSQL）
# ============================================
DB_HOST=your-server-ip
DB_PORT=5432
DB_NAME=resume_ai
DB_USER=postgres
DB_PASSWORD=your_secure_password

# ============================================
# 存储配置 - 使用本地模式
# ============================================
STORAGE_BACKEND=local
RESUME_STORAGE_PATH=/app/data/resumes

# ============================================
# 移除或注释掉 Supabase 配置
# ============================================
# SUPABASE_URL=https://xxx.supabase.co
# SUPABASE_ANON_KEY=xxx
# SUPABASE_SERVICE_ROLE_KEY=xxx

# ============================================
# AI 配置（NVIDIA API 保持不变）
# ============================================
NVIDIA_API_KEY=your-nvidia-api-key
NVIDIA_MODEL=meta/llama-3.3-70b-instruct
NVIDIA_API_URL=https://integrate.api.nvidia.com/v1/chat/completions

# ============================================
# 飞书配置（保持不变）
# ============================================
FEISHU_APP_ID=your-feishu-app-id
FEISHU_APP_SECRET=your-feishu-app-secret
FEISHU_CHAT_ID=oc_xxx
SYSTEM_URL=http://your-server-ip

# ============================================
# 安全配置
# ============================================
JWT_SECRET=your-jwt-secret-key-change-this
```

### 创建本地存储适配器（如果需要）

项目已内置 `LocalStorageAdapter`，只需确保环境变量设置正确即可。

---

## 数据迁移

### 从 Supabase 导出数据

1. 登录 Supabase Dashboard
2. 进入 Table Editor
3. 导出各个表的数据为 CSV：
   - `jobs`
   - `candidates`
   - `interviews`
   - `user_roles`

### 导入数据到 PostgreSQL

```bash
# 方法1：使用 psql
docker exec -it resume-ai-postgres psql -U postgres -d resume_ai -c "\copy jobs FROM '/tmp/jobs.csv' DELIMITER ',' CSV HEADER;"
docker exec -it resume-ai-postgres psql -U postgres -d resume_ai -c "\copy candidates FROM '/tmp/candidates.csv' DELIMITER ',' CSV HEADER;"
docker exec -it resume-ai-postgres psql -U postgres -d resume_ai -c "\copy interviews FROM '/tmp/interviews.csv' DELIMITER ',' CSV HEADER;"
docker exec -it resume-ai-postgres psql -U postgres -d resume_ai -c "\copy user_roles FROM '/tmp/user_roles.csv' DELIMITER ',' CSV HEADER;"

# 方法2：使用 pgAdmin 工具导入
```

### 迁移简历文件

如果使用 MinIO：
1. 在 MinIO Console 中创建对应文件夹
2. 上传简历文件到 `resumes` bucket

如果使用本地存储：
```bash
# 创建存储目录
mkdir -p /app/data/resumes

# 从 Supabase Storage 下载所有简历
# 使用项目中的脚本或手动下载

# 设置权限
chmod -R 755 /app/data/resumes
chown -R 1000:1000 /app/data/resumes
```

---

## 文件存储架构说明

### 存储组件概览

| 文件类型 | 存储位置 | 访问方式 | 后端路由 |
|---------|---------|---------|---------|
| 简历文件 | PostgreSQL (resume_path字段) + MinIO/S3 | 通过 Storage API 返回公开 URL | SupabaseStorageAdapter |
| 作品/视频 | 本地文件系统 | 通过后端 API 流式返回 | `/api/candidates/{id}/attachments/{index}/file` |
| 结构化数据 | PostgreSQL | REST API | Supabase Python SDK |

### 文件访问链路

#### 1. 简历文件上传和查看

```
前端 → 后端 API → Supabase Storage/MinIO → 返回公开 URL → 浏览器直接访问
```

**特点**：
- 上传后文件存储在 MinIO 的 `resumes` bucket 中
- 文件路径保存在 `candidates.resume_path` 字段（如 `supabase://abc123_1_candidate.pdf`）
- 查看时通过 Storage API 获取公开 URL，浏览器直接访问

#### 2. 作品/视频上传和查看

```
前端 → 后端 API → 本地文件系统 (database/attachments/{candidate_id}/) → StreamingResponse
```

**特点**：
- 上传后文件保存在服务器本地 `database/attachments/{candidate_id}/` 目录
- 元数据（文件名、大小、类型）保存在 `candidates.attachments` JSON 字段
- 查看时通过后端 API 流式返回，URL 格式：`/api/candidates/{id}/attachments/{index}/file`

### 目录结构

```
/opt/resume-ai/
├── docker-compose.yml
├── .env
├── database/
│   ├── attachments/          # 作品/视频文件存储目录
│   │   └── {candidate_id}/
│   │       ├── file1.pdf
│   │       ├── video.mp4
│   │       └── image.jpg
│   └── resumes/              # 简历文件存储目录（使用本地模式时）
│       └── {candidate_id}_candidate.pdf
└── data/
    └── (其他数据文件)
```

### Docker Volume 挂载配置（关键）

必须在 `docker-compose.yml` 中正确配置 volume 挂载，否则文件上传和访问会失败：

```yaml
services:
  backend:
    image: resume-ai-backend:latest
    container_name: resume-ai-backend
    ports:
      - "8000:8000"
    environment:
      - STORAGE_BACKEND=local
      - RESUME_STORAGE_PATH=/app/database/resumes
    volumes:
      # 关键：挂载数据库文件目录
      - ./database/attachments:/app/database/attachments
      - ./database/resumes:/app/database/resumes
    restart: unless-stopped
```

### 完整的 docker-compose.yml 示例

```yaml
version: '3.8'

services:
  # PostgreSQL 数据库
  postgres:
    image: postgres:15-alpine
    container_name: resume-ai-postgres
    environment:
      POSTGRES_DB: resume_ai
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-your_secure_password_here}
      PGDATA: /var/lib/postgresql/data/pgdata
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  # MinIO 对象存储（用于简历）
  minio:
    image: minio/minio:latest
    container_name: resume-ai-minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: ${MINIO_ROOT_USER:-minioadmin}
      MINIO_ROOT_PASSWORD: ${MINIO_ROOT_PASSWORD:-minioadmin123}
    volumes:
      - minio_data:/data
    ports:
      - "9000:9000"   # API 端口
      - "9001:9001"   # Console 端口
    restart: unless-stopped

  # 后端应用（支持简历和作品视频上传）
  backend:
    build:
      context: ..
      dockerfile: Dockerfile
    container_name: resume-ai-backend
    environment:
      - STORAGE_BACKEND=local
      - RESUME_STORAGE_PATH=/app/database/resumes
      # 其他环境变量...
    volumes:
      # 关键：挂载文件存储目录
      - ./database/attachments:/app/database/attachments
      - ./database/resumes:/app/database/resumes
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - minio
    restart: unless-stopped

  # 前端 Nginx
  frontend:
    image: nginx:alpine
    container_name: resume-ai-frontend
    volumes:
      - ../frontend/dist:/usr/share/nginx/html:ro
      - ./nginx.conf:/etc/nginx/conf.d/default.conf:ro
    ports:
      - "80:80"
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  postgres_data:
  minio_data:
```

### 目录权限设置

```bash
# 创建目录结构
sudo mkdir -p /opt/resume-ai/database/attachments
sudo mkdir -p /opt/resume-ai/database/resumes

# 设置权限（Docker 容器通常以 1000:1000 用户运行）
sudo chown -R 1000:1000 /opt/resume-ai/database
sudo chmod -R 755 /opt/resume-ai/database

# 验证权限
ls -la /opt/resume-ai/database/
```

### 同事访问服务的完整流程

部署完成后，同事们通过以下方式使用系统：

```
1. 打开浏览器访问：http://your-server-ip
2. 登录系统
3. 进入「简历上传」页面，上传简历
4. 上传成功后，可上传作品/视频附件
5. 进入「候选人管理」，查看候选人详情和作品
```

**访问的文件类型**：

| 操作 | 文件类型 | 访问地址 | 说明 |
|------|---------|---------|------|
| 上传简历 | PDF/DOCX | 后端 API → MinIO | 自动存储 |
| 查看简历 | PDF/DOCX | MinIO 公开 URL | 浏览器直接打开 |
| 上传作品 | MP4/MOV/JPG/PDF 等 | 后端 API → 本地文件系统 | 自动存储 |
| 查看作品 | MP4/MOV/JPG/PDF 等 | 后端 API 流式返回 | 通过 video/audio/img 标签播放/显示 |

### 验证文件访问

```bash
# 1. 测试后端 API 健康状态
curl http://localhost:8000/api/health

# 2. 测试作品文件访问（需要有测试数据）
curl -I http://localhost:8000/api/candidates/1/attachments/0/file

# 3. 检查目录中的文件
ls -la /opt/resume-ai/database/attachments/
ls -la /opt/resume-ai/database/attachments/1/  # 查看候选人ID=1的作品

# 4. 检查 MinIO 中的简历
docker exec -it resume-ai-minio mc ls local/resumes/
```

---

## 验证部署

### 1. 验证数据库连接

```bash
# 测试 PostgreSQL 连接
docker exec -it resume-ai-postgres psql -U postgres -d resume_ai -c "SELECT version();"

# 或使用外部客户端
psql -h your-server-ip -U postgres -d resume_ai
```

### 2. 验证存储服务

```bash
# 验证 MinIO
curl http://your-server-ip:9000/minio/health/live

# 或在浏览器访问 MinIO Console
http://your-server-ip:9001
```

### 3. 启动应用测试

```bash
# 重新构建并启动后端
cd /path/to/resume-ai-project
docker build -t resume-ai-backend .
docker run -d \
  --name resume-ai-backend \
  -p 8000:8000 \
  --env-file .env \
  -v /opt/resume-ai/data:/app/data \
  resume-ai-backend

# 测试 API
curl http://localhost:8000/api/health
```

### 4. 验证完整流程

1. 上传一份简历测试
2. 检查候选人列表
3. 触发 AI 评分
4. 验证简历文件存储

---

## 常见问题

### Q1: PostgreSQL 连接被拒绝

**问题**：远程连接 PostgreSQL 失败

**解决**：
```bash
# 1. 检查 pg_hba.conf 配置
sudo nano /etc/postgresql/15/main/pg_hba.conf
# 确保包含：host all all 0.0.0.0/0 md5

# 2. 检查 postgresql.conf
sudo nano /etc/postgresql/15/main/postgresql.conf
# 确保：listen_addresses = '*'

# 3. 重启 PostgreSQL
sudo systemctl restart postgresql
```

### Q2: MinIO bucket 创建失败

**问题**：minio-init 容器报错

**解决**：
```bash
# 手动创建 bucket
docker exec -it resume-ai-minio mc alias set myminio http://localhost:9000 minioadmin minioadmin123
docker exec -it resume-ai-minio mc mb myminio/resumes
docker exec -it resume-ai-minio mc anonymous set download myminio/resumes
```

### Q3: 简历上传失败

**问题**：存储路径权限错误

**解决**：
```bash
# 检查目录权限
ls -la /opt/resume-ai/data/resumes

# 修复权限
sudo chown -R 1000:1000 /opt/resume-ai/data
sudo chmod -R 755 /opt/resume-ai/data
```

### Q4: Docker 网络问题

**问题**：容器间无法通信

**解决**：
```bash
# 检查网络
docker network ls
docker network inspect resume-ai_default

# 重建网络
docker compose down
docker compose up -d
```

### Q5: 数据库迁移后序列不连续

**问题**：导入数据后 ID 序列错乱

**解决**：
```sql
-- 为每个表重置序列
SELECT setval('jobs_id_seq', (SELECT MAX(id) FROM jobs));
SELECT setval('candidates_id_seq', (SELECT MAX(id) FROM candidates));
SELECT setval('interviews_id_seq', (SELECT MAX(id) FROM interviews));
SELECT setval('user_roles_id_seq', (SELECT MAX(id) FROM user_roles));
```

---

## 快速参考

### 常用命令

```bash
# 启动所有服务
cd /opt/resume-ai && docker compose up -d

# 停止所有服务
cd /opt/resume-ai && docker compose down

# 查看日志
docker compose logs -f [service_name]

# 重启特定服务
docker compose restart [service_name]

# 进入 PostgreSQL
docker exec -it resume-ai-postgres psql -U postgres -d resume_ai

# 进入 MinIO Console
docker exec -it resume-ai-minio mc alias set local http://localhost:9000 minioadmin minioadmin123
docker exec -it resume-ai-minio mc ls local/resumes/
```

### 端口说明

| 端口 | 服务 | 说明 |
|------|------|------|
| 5432 | PostgreSQL | 数据库端口 |
| 9000 | MinIO API | S3 兼容 API |
| 9001 | MinIO Console | Web 管理界面 |
| 8000 | 后端 API | 应用服务 |
| 80 | Nginx/前端 | Web 界面 |

---

## 下一步

1. 配置 SSL/HTTPS（使用 Let's Encrypt）
2. 设置定期备份（数据库 + 文件存储）
3. 配置监控（Prometheus + Grafana）
4. 设置日志收集（ELK 或 Loki）

---

*文档版本：v1.0*
*最后更新：2025-01-11*