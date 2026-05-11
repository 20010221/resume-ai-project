-- 反馈功能数据库迁移脚本
-- 请在 Supabase SQL Editor 中执行此脚本

-- ============================================
-- 1. candidates表新增attachments字段
-- ============================================
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS attachments JSONB DEFAULT '[]'::jsonb;

COMMENT ON COLUMN candidates.attachments IS '附件信息，JSON数组格式存储';

-- ============================================
-- 2. hr_interviewers表(面试官管理)
-- ============================================
CREATE TABLE IF NOT EXISTS hr_interviewers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    department TEXT,
    contact TEXT,
    feishu_user_id VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_hr_interviewers_name ON hr_interviewers(name);
CREATE INDEX IF NOT EXISTS idx_hr_interviewers_department ON hr_interviewers(department);
CREATE INDEX IF NOT EXISTS idx_hr_interviewers_active ON hr_interviewers(is_active);

COMMENT ON TABLE hr_interviewers IS '面试官管理表';
COMMENT ON COLUMN hr_interviewers.name IS '面试官姓名';
COMMENT ON COLUMN hr_interviewers.department IS '所属部门';
COMMENT ON COLUMN hr_interviewers.contact IS '联系方式';
COMMENT ON COLUMN hr_interviewers.feishu_user_id IS '飞书用户ID，用于通知';
COMMENT ON COLUMN hr_interviewers.is_active IS '是否在职';
COMMENT ON COLUMN hr_interviewers.updated_at IS '最后更新时间';

-- ============================================
-- 3. interviews表新增字段
-- ============================================
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS interview_type VARCHAR(50) DEFAULT '初试';
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS interview_format VARCHAR(50) DEFAULT '线下';
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS meeting_link TEXT;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS cancel_reason TEXT;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS confirmation_status VARCHAR(50) DEFAULT '待确认';

COMMENT ON COLUMN interviews.interview_type IS '面试类型: 初试/复试';
COMMENT ON COLUMN interviews.interview_format IS '面试形式: 线上/线下';
COMMENT ON COLUMN interviews.meeting_link IS '线上面试链接';
COMMENT ON COLUMN interviews.cancel_reason IS '取消原因';
COMMENT ON COLUMN interviews.confirmation_status IS '确认状态: 待确认/已确认/已取消';

-- ============================================
-- 4. announcements表(公告管理)
-- ============================================
CREATE TABLE IF NOT EXISTS announcements (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    target_roles JSONB DEFAULT '["director","hr","boss"]'::jsonb,
    publish_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    created_by TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_announcements_active ON announcements(is_active);
CREATE INDEX IF NOT EXISTS idx_announcements_publish_time ON announcements(publish_time DESC);

COMMENT ON TABLE announcements IS '公告管理表';
COMMENT ON COLUMN announcements.title IS '公告标题';
COMMENT ON COLUMN announcements.content IS '公告内容';
COMMENT ON COLUMN announcements.target_roles IS '目标角色，JSON数组格式，如["director","hr","boss"]';
COMMENT ON COLUMN announcements.publish_time IS '发布时间';
COMMENT ON COLUMN announcements.is_active IS '是否生效';
COMMENT ON COLUMN announcements.created_by IS '创建人';

-- ============================================
-- 5. job_interviewers关联表(面试-面试官多对多关系)
-- ============================================
CREATE TABLE IF NOT EXISTS job_interviewers_rls (
    id SERIAL PRIMARY KEY,
    job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    interviewer_id INTEGER NOT NULL REFERENCES hr_interviewers(id) ON DELETE CASCADE,
    is_primary BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(job_id, interviewer_id)
);

CREATE INDEX IF NOT EXISTS idx_job_interviewers_rls_job_id ON job_interviewers_rls(job_id);
CREATE INDEX IF NOT EXISTS idx_job_interviewers_rls_interviewer_id ON job_interviewers_rls(interviewer_id);
CREATE INDEX IF NOT EXISTS idx_job_interviewers_rls_primary ON job_interviewers_rls(job_id, is_primary);

COMMENT ON TABLE job_interviewers_rls IS '岗位面试官关联表(多对多关系)';
COMMENT ON COLUMN job_interviewers_rls.job_id IS '关联岗位ID';
COMMENT ON COLUMN job_interviewers_rls.interviewer_id IS '关联面试官ID';
COMMENT ON COLUMN job_interviewers_rls.is_primary IS '是否为主面试官';

-- ============================================
-- 6. 启用RLS
-- ============================================
ALTER TABLE hr_interviewers ENABLE ROW LEVEL SECURITY;
ALTER TABLE announcements ENABLE ROW LEVEL SECURITY;
ALTER TABLE job_interviewers_rls ENABLE ROW LEVEL SECURITY;

-- ============================================
-- 7. 创建RLS策略
-- ============================================

-- hr_interviewers表策略
DROP POLICY IF EXISTS "HR and director can view hr_interviewers" ON hr_interviewers;
DROP POLICY IF EXISTS "HR and director can insert hr_interviewers" ON hr_interviewers;
DROP POLICY IF EXISTS "HR and director can update hr_interviewers" ON hr_interviewers;
DROP POLICY IF EXISTS "HR and director can delete hr_interviewers" ON hr_interviewers;
DROP POLICY IF EXISTS "Service role bypass hr_interviewers" ON hr_interviewers;

CREATE POLICY "HR and director can view hr_interviewers" ON hr_interviewers
    FOR SELECT TO authenticated USING (is_hr());

CREATE POLICY "HR and director can insert hr_interviewers" ON hr_interviewers
    FOR INSERT TO authenticated WITH CHECK (is_hr());

CREATE POLICY "HR and director can update hr_interviewers" ON hr_interviewers
    FOR UPDATE TO authenticated USING (is_hr());

CREATE POLICY "HR and director can delete hr_interviewers" ON hr_interviewers
    FOR DELETE TO authenticated USING (is_hr());

CREATE POLICY "Service role bypass hr_interviewers" ON hr_interviewers
    FOR ALL TO service_role USING (true) WITH CHECK (true);

-- announcements表策略
DROP POLICY IF EXISTS "HR and director can view announcements" ON announcements;
DROP POLICY IF EXISTS "HR and director can insert announcements" ON announcements;
DROP POLICY IF EXISTS "HR and director can update announcements" ON announcements;
DROP POLICY IF EXISTS "HR and director can delete announcements" ON announcements;
DROP POLICY IF EXISTS "Service role bypass announcements" ON announcements;

CREATE POLICY "HR and director can view announcements" ON announcements
    FOR SELECT TO authenticated USING (is_hr());

CREATE POLICY "HR and director can insert announcements" ON announcements
    FOR INSERT TO authenticated WITH CHECK (is_hr());

CREATE POLICY "HR and director can update announcements" ON announcements
    FOR UPDATE TO authenticated USING (is_hr());

CREATE POLICY "HR and director can delete announcements" ON announcements
    FOR DELETE TO authenticated USING (is_hr());

CREATE POLICY "Service role bypass announcements" ON announcements
    FOR ALL TO service_role USING (true) WITH CHECK (true);

-- job_interviewers_rls表策略
DROP POLICY IF EXISTS "HR and director can view job_interviewers_rls" ON job_interviewers_rls;
DROP POLICY IF EXISTS "HR and director can insert job_interviewers_rls" ON job_interviewers_rls;
DROP POLICY IF EXISTS "HR and director can update job_interviewers_rls" ON job_interviewers_rls;
DROP POLICY IF EXISTS "HR and director can delete job_interviewers_rls" ON job_interviewers_rls;
DROP POLICY IF EXISTS "Service role bypass job_interviewers_rls" ON job_interviewers_rls;

CREATE POLICY "HR and director can view job_interviewers_rls" ON job_interviewers_rls
    FOR SELECT TO authenticated USING (is_hr());

CREATE POLICY "HR and director can insert job_interviewers_rls" ON job_interviewers_rls
    FOR INSERT TO authenticated WITH CHECK (is_hr());

CREATE POLICY "HR and director can update job_interviewers_rls" ON job_interviewers_rls
    FOR UPDATE TO authenticated USING (is_hr());

CREATE POLICY "HR and director can delete job_interviewers_rls" ON job_interviewers_rls
    FOR DELETE TO authenticated USING (is_hr());

CREATE POLICY "Service role bypass job_interviewers_rls" ON job_interviewers_rls
    FOR ALL TO service_role USING (true) WITH CHECK (true);

-- ============================================
-- 回滚脚本(注释形式)
-- ============================================
/*
-- 回滚脚本: 如需回滚, 依次执行以下语句

-- 1. 删除RLS策略
DROP POLICY IF EXISTS "HR and director can view hr_interviewers" ON hr_interviewers;
DROP POLICY IF EXISTS "HR and director can insert hr_interviewers" ON hr_interviewers;
DROP POLICY IF EXISTS "HR and director can update hr_interviewers" ON hr_interviewers;
DROP POLICY IF EXISTS "HR and director can delete hr_interviewers" ON hr_interviewers;
DROP POLICY IF EXISTS "Service role bypass hr_interviewers" ON hr_interviewers;

DROP POLICY IF EXISTS "HR and director can view announcements" ON announcements;
DROP POLICY IF EXISTS "HR and director can insert announcements" ON announcements;
DROP POLICY IF EXISTS "HR and director can update announcements" ON announcements;
DROP POLICY IF EXISTS "HR and director can delete announcements" ON announcements;
DROP POLICY IF EXISTS "Service role bypass announcements" ON announcements;

DROP POLICY IF EXISTS "HR and director can view job_interviewers_rls" ON job_interviewers_rls;
DROP POLICY IF EXISTS "HR and director can insert job_interviewers_rls" ON job_interviewers_rls;
DROP POLICY IF EXISTS "HR and director can update job_interviewers_rls" ON job_interviewers_rls;
DROP POLICY IF EXISTS "HR and director can delete job_interviewers_rls" ON job_interviewers_rls;
DROP POLICY IF EXISTS "Service role bypass job_interviewers_rls" ON job_interviewers_rls;

-- 2. 禁用RLS
ALTER TABLE hr_interviewers DISABLE ROW LEVEL SECURITY;
ALTER TABLE announcements DISABLE ROW LEVEL SECURITY;
ALTER TABLE job_interviewers_rls DISABLE ROW LEVEL SECURITY;

-- 3. 删除表
DROP TABLE IF EXISTS job_interviewers_rls CASCADE;
DROP TABLE IF EXISTS announcements CASCADE;
DROP TABLE IF EXISTS hr_interviewers CASCADE;

-- 4. 删除interviews表新增字段
ALTER TABLE interviews DROP COLUMN IF EXISTS interview_type;
ALTER TABLE interviews DROP COLUMN IF EXISTS interview_format;
ALTER TABLE interviews DROP COLUMN IF EXISTS meeting_link;
ALTER TABLE interviews DROP COLUMN IF EXISTS cancel_reason;
ALTER TABLE interviews DROP COLUMN IF EXISTS confirmation_status;

-- 5. 删除candidates表新增字段
ALTER TABLE candidates DROP COLUMN IF EXISTS attachments;
*/
