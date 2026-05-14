# AI辅助招聘管理系统 - Linux服务器部署指南

## 📋 部署概述

本项目已完全Docker化，支持一键部署到Linux服务器。

### 技术架构

| 组件 | 镜像/技术 | 端口 |
|------|----------|------|
| 后端 | Python 3.11 + FastAPI + Uvicorn | 8000 |
| 前端 | Nginx Alpine (静态页面) | 80 |
| 数据库 | Supabase (云服务，无需服务器安装) | - |

### 服务器要求

- **操作系统**: Ubuntu 20.04+ / CentOS 7+ / Debian 10+
- **Docker**: 20.10+
- **Docker Compose**: v2+
- **网络**: 能够访问外网
- **配置**: 建议 2核2G 内存以上

---

## 🚀 快速部署

### 步骤1: 服务器环境准备

```bash
# Ubuntu/Debian 安装Docker
sudo apt update
sudo apt install -y docker.io docker-compose

# 启动Docker服务
sudo systemctl start docker
sudo systemctl enable docker

# 验证安装
docker --version
docker-compose --version
```

### 步骤2: 上传并解压项目

```bash
# 创建项目目录
sudo mkdir -p /opt/resume-ai
cd /opt/resume-ai

# 上传 resume-ai-deployment.zip 到此目录
# 然后解压
sudo unzip resume-ai-deployment.zip -d .

# 查看文件结构
ls -la
```

### 步骤3: 配置环境变量

```bash
# 进入后端目录
cd backend

# 复制环境变量模板
sudo cp .env.example .env

# 编辑配置文件
sudo nano .env
```

**必须配置以下变量：**

| 变量名 | 说明 | 获取方式 |
|--------|------|----------|
| SUPABASE_URL | Supabase项目URL | Supabase Dashboard |
| SUPABASE_ANON_KEY | Supabase公开密钥 | Supabase Dashboard |
| SUPABASE_SERVICE_ROLE_KEY | Supabase服务密钥 | Supabase Dashboard |
| NVIDIA_API_KEY | NVIDIA API密钥 | https://build.nvidia.com/ |
| FEISHU_APP_ID | 飞书应用ID | 飞书开放平台 |
| FEISHU_APP_SECRET | 飞书应用密钥 | 飞书开放平台 |
| FEISHU_CHAT_ID | 飞书群ID | 飞书群设置 |
| JWT_SECRET | JWT加密密钥 | 自定义（随机字符串） |
| SYSTEM_URL | 系统访问地址 | `http://服务器IP:80` |

### 步骤4: 初始化数据库

1. 登录 [Supabase Dashboard](https://supabase.com/dashboard)
2. 进入你的项目 → SQL Editor
3. 按顺序执行以下文件：
   - `init_db.sql` - 创建所有表结构
   - `supabase_add_*.sql` - 根据需要执行的扩展

### 步骤5: 启动服务

```bash
# 构建并启动Docker容器
sudo docker-compose up -d --build

# 查看容器状态
sudo docker-compose ps

# 查看日志（如果需要排查问题）
sudo docker-compose logs -f backend
sudo docker-compose logs -f frontend
```

### 步骤6: 验证部署

- **前端访问**: http://服务器IP:80
- **API文档**: http://服务器IP:8000/docs
- **健康检查**: http://服务器IP:8000/api/health

---

## 🔧 常用运维命令

```bash
# 停止服务
sudo docker-compose down

# 重启服务
sudo docker-compose restart

# 重新构建（代码更新后）
sudo docker-compose up -d --build

# 查看容器资源使用
sudo docker stats

# 进入后端容器（调试用）
sudo docker exec -it resume-ai_backend_1 /bin/bash
```

---

## 🔒 安全注意事项

1. **.env文件**: 包含敏感密钥，请确保文件权限为600
   ```bash
   chmod 600 backend/.env
   ```

2. **防火墙配置**: 确保80和8000端口开放
   ```bash
   sudo ufw allow 80/tcp
   sudo ufw allow 8000/tcp
   ```

3. **生产环境建议**:
   - 使用HTTPS配置Nginx
   - 将JWT_SECRET设置为强密码
   - 定期更新API密钥

---

## ❓ 常见问题

**Q: Docker容器启动失败？**
A: 检查.env配置是否正确，然后运行 `docker-compose logs backend` 查看错误日志

**Q: 前端无法访问？**
A: 检查防火墙是否开放80端口，确认frontend容器状态正常

**Q: 数据库连接失败？**
A: 确认SUPABASE_URL和密钥配置正确，服务器能否访问外网

**Q: AI功能不工作？**
A: 检查NVIDIA_API_KEY是否有效，运行 `docker-compose logs backend` 查看API调用日志

---

## 📞 联系方式

如有问题，请联系项目开发者。
