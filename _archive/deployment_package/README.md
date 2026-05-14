# AI辅助招聘管理系统

## 项目简介

AI辅助招聘管理系统是一个智能化的招聘管理平台，通过AI技术简化招聘流程，提高招聘效率。系统实现了简历管理、AI智能评分、面试流程管理和实时状态看板等核心功能。

## 技术栈

- **前端**：React + Vite + Ant Design
- **后端**：FastAPI + Python 3.11+
- **数据库**：Supabase (PostgreSQL)
- **AI集成**：NVIDIA NIM API (LLM)

## 功能特性

1. **简历管理**：支持PDF/DOCX/TXT格式简历上传、预览和管理
2. **AI智能评分**：利用LLM自动分析简历，评估候选人匹配度
3. **面试流程管理**：面试安排、跟踪和反馈记录
4. **实时状态看板**：实时显示招聘数据和候选人状态
5. **岗位管理**：发布岗位、设置薪资范围、关联AI评分标准
6. **多角色权限**：支持总监(director)、HR、普通用户角色

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+
- Supabase账户
- NVIDIA API Key

### 安装步骤

#### 1. 克隆项目

```bash
git clone <repository-url>
cd resume-ai-project
```

#### 2. 配置环境变量

```bash
# 复制环境变量模板
cp backend/.env.example backend/.env

# 编辑 backend/.env 填写配置
```

需要配置的环境变量：
- `SUPABASE_URL` - Supabase项目URL
- `SUPABASE_SERVICE_ROLE_KEY` - Supabase服务角色密钥
- `NVIDIA_API_KEY` - NVIDIA API密钥

#### 3. 初始化数据库

在Supabase SQL Editor中执行 `init_db.sql` 文件内容

#### 4. 启动服务

**Windows用户**：
双击运行 `start.bat`

**手动启动**：
```bash
# 后端
cd backend
pip install -r requirements.txt
uvicorn main:app --reload

# 前端（新终端）
cd frontend
npm install
npm run dev
```

### 访问地址

- 前端：http://localhost:5173
- 后端API：http://localhost:8000
- API文档：http://localhost:8000/docs

## Docker部署

```bash
# 构建并启动
docker-compose up -d --build

# 访问
http://localhost
```

## 项目结构

```
resume-ai-project/
├── backend/               # 后端代码
│   ├── app/
│   │   ├── api/          # API路由
│   │   ├── models/       # 数据模型
│   │   ├── schemas/      # Pydantic模型
│   │   ├── services/     # 业务逻辑
│   │   └── middleware/   # 中间件
│   ├── .env.example      # 环境变量模板
│   └── requirements.txt  # Python依赖
├── frontend/              # 前端代码
│   ├── src/
│   │   ├── pages/        # 页面组件
│   │   └── utils/        # 工具函数
│   └── package.json
├── init_db.sql           # 数据库初始化SQL
├── docker-compose.yml    # Docker编排
├── Dockerfile            # Docker镜像
├── start.bat             # Windows启动脚本
└── README.md
```

## 用户角色

| 角色 | 权限 |
|------|------|
| director | 发布岗位、管理候选人、安排面试、查看所有数据 |
| hr | 上传简历、管理候选人、安排面试 |
| user | 查看数据 |

## 注意事项

1. **API密钥安全**：请勿将 `.env` 文件提交到代码仓库
2. **并发控制**：系统限制最多3个并发AI分析任务
3. **文件存储**：简历文件存储在 `backend/database/resumes/` 目录
4. **数据库**：使用Supabase托管PostgreSQL，需要在控制台创建表

## 常见问题

**Q: 启动后无法连接数据库？**
A: 检查 `.env` 中的Supabase配置是否正确，确保已在Supabase中执行 `init_db.sql`

**Q: AI评分失败？**
A: 检查NVIDIA API Key是否有效，查看后端日志获取详细错误信息

**Q: 前端无法访问后端API？**
A: 确保后端服务已启动，检查CORS配置

## License

MIT