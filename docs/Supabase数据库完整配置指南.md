# Supabase数据库完整配置指南

## 概述

本文档包含AI辅助招聘管理系统的完整数据库配置，包括：
- 数据库表结构
- 角色权限定义
- RLS（行级安全）策略
- 完整的SQL脚本

**使用场景**：当需要在新的Supabase项目上部署相同的系统时，按照本文档一步步执行即可。

---

## 一、角色权限体系

### 1.1 角色定义

| 角色代码 | 角色名称 | 权限说明 |
|----------|----------|----------|
| `boss` | 老板 | 最高权限，拥有所有功能，包括用户管理 |
| `director` | 总监 | 管理岗位、审批候选人、安排面试、系统设置 |
| `hr` | HR | 上传简历、查看候选人、查看面试 |
| `user` | 普通用户 | 默认角色，无特殊权限 |

### 1.2 权限矩阵

| 功能 | boss | director | hr | user |
|------|------|----------|-----|------|
| 查看岗位 | ✅ | ✅ | ✅ | ✅ |
| 创建/编辑/删除岗位 | ✅ | ✅ | ❌ | ❌ |
| 查看候选人 | ✅ | ✅ | ✅ | ❌ |
| 创建/编辑/删除候选人 | ✅ | ✅ | ✅ | ❌ |
| 查看面试 | ✅ | ✅ | ✅ | ❌ |
| 创建/编辑/删除面试 | ✅ | ✅ | ✅ | ❌ |
| 用户管理 | ✅ | ❌ | ❌ | ❌ |
| 系统设置 | ✅ | ✅ | ❌ | ❌ |

---

## 二、数据库表结构

### 2.1 表关系图

```
user_roles (用户角色表)
    ↓
jobs (岗位表) ← candidates (候选人表) → interviews (面试表)
```

### 2.2 表结构详情

#### 表1: user_roles (用户角色表)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | SERIAL PRIMARY KEY | 主键 |
| user_id | TEXT NOT NULL UNIQUE | Supabase用户ID |
| email | TEXT NOT NULL | 用户邮箱 |
| role | TEXT NOT NULL DEFAULT 'user' | 角色：boss/director/hr/user |
| created_at | TIMESTAMP | 创建时间 |

#### 表2: jobs (岗位表)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | SERIAL PRIMARY KEY | 主键 |
| title | TEXT NOT NULL | 岗位名称 |
| salary_range | TEXT | 薪资范围 |
| description | TEXT NOT NULL | 岗位描述 |
| requirements | TEXT NOT NULL | 任职要求 |
| department | TEXT NOT NULL | 所属部门 |
| job_category | TEXT | 岗位类别 |
| experience | TEXT | 经验要求 |
| education | TEXT | 学历要求 |
| created_at | TIMESTAMP | 创建时间 |

#### 表3: candidates (候选人表)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | SERIAL PRIMARY KEY | 主键 |
| name | TEXT NOT NULL | 姓名 |
| email | TEXT NOT NULL | 邮箱 |
| phone | TEXT | 电话 |
| job_category | TEXT | 应聘岗位类别 |
| job_id | INTEGER | 关联岗位ID |
| resume_path | TEXT | 简历路径 |
| status | TEXT DEFAULT '待筛选' | 状态 |
| read_status | TEXT DEFAULT '未读' | 阅读状态 |
| score | INTEGER | 评分 |
| education | TEXT | 学历 |
| major | TEXT | 专业 |
| work_years | TEXT | 工作年限 |
| skills | TEXT | 技能 |
| score_reason | TEXT | 评分原因 |
| score_highlights | TEXT | 亮点 |
| score_concerns | TEXT | 关注点 |
| recommendation | TEXT | 推荐意见 |
| processing_status | TEXT DEFAULT 'pending' | 处理状态 |
| status_changed_at | TIMESTAMP | 状态变更时间 |
| created_at | TIMESTAMP | 创建时间 |

#### 表4: interviews (面试表)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | SERIAL PRIMARY KEY | 主键 |
| candidate_id | INTEGER NOT NULL | 关联候选人ID |
| interviewer | TEXT | 面试官 |
| interview_date | TEXT | 面试日期 |
| interview_type | TEXT | 面试类型 |
| feedback | TEXT | 面试反馈 |
| result | TEXT | 面试结果 |
| rejection_reason | TEXT | 淘汰原因 |
| rejection_details | TEXT | 淘汰详情 |
| onboarding_date | TEXT | 入职日期 |
| created_at | TIMESTAMP | 创建时间 |

---

## 三、完整SQL脚本

### 步骤1: 创建表结构

在Supabase SQL Editor中执行以下脚本：

```sql
-- ============================================
-- 1. 岗位表 (jobs)
-- ============================================
CREATE TABLE IF NOT EXISTS jobs (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    salary_range TEXT,
    description TEXT NOT NULL,
    requirements TEXT NOT NULL,
    department TEXT NOT NULL,
    job_category TEXT,
    experience TEXT,
    education TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 2. 候选人表 (candidates)
-- ============================================
CREATE TABLE IF NOT EXISTS candidates (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT,
    job_category TEXT,
    job_id INTEGER REFERENCES jobs(id) ON DELETE SET NULL,
    resume_path TEXT,
    status TEXT DEFAULT '待筛选',
    read_status TEXT DEFAULT '未读',
    score INTEGER,
    education TEXT,
    major TEXT,
    work_years TEXT,
    skills TEXT,
    score_reason TEXT,
    score_highlights TEXT,
    score_concerns TEXT,
    recommendation TEXT,
    processing_status TEXT DEFAULT 'pending',
    status_changed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 3. 面试表 (interviews)
-- ============================================
CREATE TABLE IF NOT EXISTS interviews (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    interviewer TEXT,
    interview_date TEXT,
    interview_type TEXT,
    feedback TEXT,
    result TEXT,
    rejection_reason TEXT,
    rejection_details TEXT,
    onboarding_date TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 4. 用户角色表 (user_roles)
-- ============================================
CREATE TABLE IF NOT EXISTS user_roles (
    id SERIAL PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

### 步骤2: 创建索引

```sql
-- ============================================
-- 5. 创建索引以提高查询性能
-- ============================================
CREATE INDEX IF NOT EXISTS idx_candidates_status ON candidates(status);
CREATE INDEX IF NOT EXISTS idx_candidates_job_id ON candidates(job_id);
CREATE INDEX IF NOT EXISTS idx_candidates_created_at ON candidates(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_candidates_status_changed_at ON candidates(status_changed_at);
CREATE INDEX IF NOT EXISTS idx_interviews_candidate_id ON interviews(candidate_id);
CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC);
```

### 步骤3: 启用RLS

```sql
-- ============================================
-- 6. 启用行级安全策略 (RLS)
-- ============================================
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE candidates ENABLE ROW LEVEL SECURITY;
ALTER TABLE interviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_roles ENABLE ROW LEVEL SECURITY;
```

### 步骤4: 创建角色检查函数

```sql
-- ============================================
-- 7. 创建角色检查函数
-- ============================================

-- 检查是否为总监(boss或director)
CREATE OR REPLACE FUNCTION is_director()
RETURNS BOOLEAN AS $$
BEGIN
  RETURN EXISTS (
    SELECT 1 FROM user_roles 
    WHERE user_id = auth.uid()::text 
    AND role IN ('director', 'boss')
  );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- 检查是否为HR或更高级别(boss/director/hr)
CREATE OR REPLACE FUNCTION is_hr()
RETURNS BOOLEAN AS $$
BEGIN
  RETURN EXISTS (
    SELECT 1 FROM user_roles 
    WHERE user_id = auth.uid()::text 
    AND role IN ('director', 'boss', 'hr')
  );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- 检查是否为BOSS
CREATE OR REPLACE FUNCTION is_boss()
RETURNS BOOLEAN AS $$
BEGIN
  RETURN EXISTS (
    SELECT 1 FROM user_roles 
    WHERE user_id = auth.uid()::text 
    AND role = 'boss'
  );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;
```

### 步骤5: 创建RLS策略

```sql
-- ============================================
-- 8. 创建RLS策略
-- ============================================

-- ===== 岗位表策略 =====
-- 所有认证用户可查看
CREATE POLICY "All authenticated can view jobs" ON jobs 
  FOR SELECT TO authenticated USING (true);
-- 仅director和boss可增删改
CREATE POLICY "Only director can insert jobs" ON jobs 
  FOR INSERT TO authenticated WITH CHECK (is_director());
CREATE POLICY "Only director can update jobs" ON jobs 
  FOR UPDATE TO authenticated USING (is_director());
CREATE POLICY "Only director can delete jobs" ON jobs 
  FOR DELETE TO authenticated USING (is_director());

-- ===== 候选人表策略 =====
-- director、boss和hr可查看和增删改
CREATE POLICY "HR and director can view candidates" ON candidates 
  FOR SELECT TO authenticated USING (is_hr());
CREATE POLICY "HR and director can insert candidates" ON candidates 
  FOR INSERT TO authenticated WITH CHECK (is_hr());
CREATE POLICY "HR and director can update candidates" ON candidates 
  FOR UPDATE TO authenticated USING (is_hr());
CREATE POLICY "HR and director can delete candidates" ON candidates 
  FOR DELETE TO authenticated USING (is_hr());

-- ===== 面试表策略 =====
-- director、boss和hr可查看和增删改
CREATE POLICY "HR and director can view interviews" ON interviews 
  FOR SELECT TO authenticated USING (is_hr());
CREATE POLICY "HR and director can insert interviews" ON interviews 
  FOR INSERT TO authenticated WITH CHECK (is_hr());
CREATE POLICY "HR and director can update interviews" ON interviews 
  FOR UPDATE TO authenticated USING (is_hr());
CREATE POLICY "HR and director can delete interviews" ON interviews 
  FOR DELETE TO authenticated USING (is_hr());

-- ===== 用户角色表策略 =====
-- director、boss和hr可查看
CREATE POLICY "HR and director can view user_roles" ON user_roles 
  FOR SELECT TO authenticated USING (is_hr());
-- 仅boss可增删改
CREATE POLICY "Only boss can insert user_roles" ON user_roles 
  FOR INSERT TO authenticated WITH CHECK (is_boss());
CREATE POLICY "Only boss can update user_roles" ON user_roles 
  FOR UPDATE TO authenticated USING (is_boss());
CREATE POLICY "Only boss can delete user_roles" ON user_roles 
  FOR DELETE TO authenticated USING (is_boss());

-- ===== 服务角色策略（后端API使用，绕过RLS）=====
CREATE POLICY "Service role bypass jobs" ON jobs FOR ALL TO service_role 
  USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass candidates" ON candidates FOR ALL TO service_role 
  USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass interviews" ON interviews FOR ALL TO service_role 
  USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass user_roles" ON user_roles FOR ALL TO service_role 
  USING (true) WITH CHECK (true);
```

---

## 四、创建BOSS账号

### 步骤1: 在前端注册第一个账号

访问系统登录页面，注册第一个账号（这将是BOSS账号）。

### 步骤2: 在Supabase中更新角色

注册完成后，在Supabase SQL Editor中执行：

```sql
-- 查看刚注册的用户
SELECT * FROM user_roles;

-- 将第一个用户设置为BOSS
UPDATE user_roles 
SET role = 'boss' 
WHERE email = '你的邮箱@example.com';

-- 或者使用user_id
UPDATE user_roles 
SET role = 'boss' 
WHERE user_id = '用户ID';
```

---

## 五、配置环境变量

在项目的 `.env` 文件中配置以下变量：

```env
SUPABASE_URL=https://你的项目ID.supabase.co
SUPABASE_ANON_KEY=你的anon_key
SUPABASE_SERVICE_ROLE_KEY=你的service_role_key
NVIDIA_API_KEY=你的nvidia_api_key
JWT_SECRET=自定义JWT密钥
```

### 获取密钥步骤：

1. 登录 Supabase Dashboard
2. 选择你的项目
3. 点击 Settings → API
4. 复制以下内容：
   - Project URL → `SUPABASE_URL`
   - anon public key → `SUPABASE_ANON_KEY`
   - service_role key → `SUPABASE_SERVICE_ROLE_KEY`

---

## 六、配置邮箱验证（重要）

### 6.1 问题描述

Supabase默认需要邮箱验证才能激活账户。对于内部系统，建议关闭此功能。

### 6.2 关闭邮箱验证

1. 登录 Supabase Dashboard
2. 选择项目
3. 进入 **Authentication → Providers**
4. 找到 **Email** provider
5. **关闭** "Confirm email" 选项
6. 点击 **Save**

### 6.3 后端自动确认（已内置）

代码已内置自动确认功能，即使未关闭邮箱验证，新用户也会被自动激活：

```python
# backend/app/services/auth_service.py
self.supabase.auth.admin.update_user_by_id(
    user_id,
    {"email_confirm": True}
)
```

---

## 七、验证配置

### 验证表结构

```sql
-- 查看所有表
SELECT table_name FROM information_schema.tables 
WHERE table_schema = 'public';

-- 查看user_roles表结构
\d user_roles

-- 查看RLS是否启用
SELECT tablename, rowsecurity FROM pg_tables 
WHERE schemaname = 'public';
```

### 验证RLS策略

```sql
-- 查看所有策略
SELECT schemaname, tablename, policyname, permissive, roles, cmd 
FROM pg_policies 
WHERE schemaname = 'public';
```

---

## 八、常见问题

### Q1: 注册后无法登录？

检查 `user_roles` 表中是否有对应的记录：
```sql
SELECT * FROM user_roles WHERE email = '你的邮箱';
```

### Q2: 权限不足？

检查用户角色：
```sql
SELECT email, role FROM user_roles;
```

### Q3: RLS策略不生效？

确保已启用RLS：
```sql
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE candidates ENABLE ROW LEVEL SECURITY;
ALTER TABLE interviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_roles ENABLE ROW LEVEL SECURITY;
```

---

## 九、快速部署检查清单

- [ ] 创建Supabase项目
- [ ] 执行步骤1: 创建表结构
- [ ] 执行步骤2: 创建索引
- [ ] 执行步骤3: 启用RLS
- [ ] 执行步骤4: 创建角色检查函数
- [ ] 执行步骤5: 创建RLS策略
- [ ] 配置环境变量
- [ ] 关闭邮箱验证（推荐）或确认后端自动确认功能正常
- [ ] 注册第一个账号
- [ ] 将第一个账号设置为BOSS
- [ ] 验证系统功能
- [ ] 测试Boss添加用户功能
