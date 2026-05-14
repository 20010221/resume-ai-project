# AI辅助招聘管理系统 - 部署包

## 快速部署指南

### 环境要求

- Docker 20.10+
- Docker Compose 2.0+
- Supabase 账户
- NVIDIA API Key

### 部署步骤

#### 1. 解压部署包

```bash
unzip resume-ai-deployment.zip
cd resume-ai-deployment
```

#### 2. 配置环境变量

```bash
cp .env.example .env
vi .env
```

必需配置项：
- `SUPABASE_URL`: Supabase 项目 URL
- `SUPABASE_ANON_KEY`: Supabase 匿名密钥
- `SUPABASE_SERVICE_ROLE_KEY`: Supabase 服务角色密钥
- `NVIDIA_API_KEY`: NVIDIA API 密钥
- `SYSTEM_URL`: 系统访问地址（如 http://your-server-ip）

#### 3. 初始化数据库

在 Supabase SQL Editor 中依次执行：
1. `init_db.sql` - 创建基础表结构
2. `supabase_*.sql` - 执行迁移脚本（按文件名顺序）

#### 4. 启动服务

```bash
chmod +x scripts/*.sh
./scripts/install.sh
```

或手动启动：
```bash
docker-compose up -d --build
```

#### 5. 访问系统

- 前端界面: http://localhost
- API 文档: http://localhost/api/docs

### 常用命令

```bash
./scripts/start.sh      # 启动服务
./scripts/stop.sh       # 停止服务
./scripts/restart.sh    # 重启服务
docker-compose logs -f  # 查看日志
```

### 配置说明

#### 必需配置

| 配置项 | 说明 | 获取方式 |
|--------|------|----------|
| SUPABASE_URL | Supabase 项目 URL | Supabase 控制台 |
| SUPABASE_ANON_KEY | Supabase 匿名密钥 | Supabase 控制台 → Settings → API |
| SUPABASE_SERVICE_ROLE_KEY | Supabase 服务角色密钥 | Supabase 控制台 → Settings → API |
| NVIDIA_API_KEY | NVIDIA API 密钥 | https://build.nvidia.com/ |
| SYSTEM_URL | 系统访问地址 | 服务器 IP 或域名 |

#### 可选配置

| 配置项 | 说明 |
|--------|------|
| FEISHU_APP_ID | 飞书应用 ID |
| FEISHU_APP_SECRET | 飞书应用密钥 |
| FEISHU_CHAT_ID | 飞书群聊 ID |
| BOSS_FEISHU_USER_ID | Boss 飞书用户 ID |
| JWT_SECRET | JWT 密钥（建议修改默认值） |

### 目录结构

```
resume-ai-deployment/
├── backend/              # 后端代码
│   ├── app/             # 应用核心代码
│   ├── scripts/         # 迁移脚本
│   ├── main.py          # 应用入口
│   └── requirements.txt # Python 依赖
├── frontend/            # 前端代码
│   └── dist/           # 构建产物
├── scripts/             # 部署脚本
│   ├── install.sh      # 安装脚本
│   ├── start.sh        # 启动脚本
│   ├── stop.sh         # 停止脚本
│   └── restart.sh      # 重启脚本
├── docker-compose.yml   # Docker 编排配置
├── Dockerfile           # Docker 镜像构建
├── nginx.conf           # Nginx 配置
├── .env.example         # 环境变量模板
├── init_db.sql          # 数据库初始化脚本
└── supabase_*.sql       # 数据库迁移脚本
```

### 故障排查

#### 无法连接数据库
- 检查 `.env` 中的 Supabase 配置是否正确
- 确保已在 Supabase 中执行 `init_db.sql`

#### AI 评分失败
- 检查 NVIDIA API Key 是否有效
- 查看后端日志: `docker-compose logs -f backend`

#### 前端无法访问后端 API
- 确保后端服务已启动
- 检查防火墙设置
- 确认 SYSTEM_URL 配置正确

## 许可证

MIT License
