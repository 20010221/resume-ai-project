-- AI辅助招聘管理系统 - 数据库初始化脚本
-- 请在 Supabase SQL Editor 中执行此脚本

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
    interview_round TEXT DEFAULT '初试',
    retest_status TEXT,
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

-- ============================================
-- 5. 创建索引以提高查询性能
-- ============================================
CREATE INDEX IF NOT EXISTS idx_candidates_status ON candidates(status);
CREATE INDEX IF NOT EXISTS idx_candidates_job_id ON candidates(job_id);
CREATE INDEX IF NOT EXISTS idx_candidates_created_at ON candidates(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_candidates_status_changed_at ON candidates(status_changed_at);
CREATE INDEX IF NOT EXISTS idx_interviews_candidate_id ON interviews(candidate_id);
CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC);

-- ============================================
-- 6. 插入默认管理员账户 (可选)
-- ============================================
-- 注意: 实际的 user_id 应该从 Supabase Auth 获取
-- INSERT INTO user_roles (user_id, email, role) VALUES ('admin-user-id', 'admin@example.com', 'director');

-- ============================================
-- 7. 启用行级安全策略 (RLS)
-- ============================================
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE candidates ENABLE ROW LEVEL SECURITY;
ALTER TABLE interviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_roles ENABLE ROW LEVEL SECURITY;

-- ============================================
-- 8. 创建角色检查函数
-- ============================================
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

CREATE OR REPLACE FUNCTION is_hr()
RETURNS BOOLEAN AS $$
BEGIN
  RETURN EXISTS (
    SELECT 1 FROM user_roles 
    WHERE user_id = auth.uid()::text 
    AND role IN ('director', 'hr', 'boss')
  );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- ============================================
-- 9. 创建RLS策略
-- ============================================

-- 岗位表策略：所有认证用户可查看，仅director可增删改
CREATE POLICY "All authenticated can view jobs" ON jobs 
  FOR SELECT TO authenticated USING (true);
CREATE POLICY "Only director can insert jobs" ON jobs 
  FOR INSERT TO authenticated WITH CHECK (is_director());
CREATE POLICY "Only director can update jobs" ON jobs 
  FOR UPDATE TO authenticated USING (is_director());
CREATE POLICY "Only director can delete jobs" ON jobs 
  FOR DELETE TO authenticated USING (is_director());

-- 候选人表策略：director和hr可查看和增删改
CREATE POLICY "HR and director can view candidates" ON candidates 
  FOR SELECT TO authenticated USING (is_hr());
CREATE POLICY "HR and director can insert candidates" ON candidates 
  FOR INSERT TO authenticated WITH CHECK (is_hr());
CREATE POLICY "HR and director can update candidates" ON candidates 
  FOR UPDATE TO authenticated USING (is_hr());
CREATE POLICY "HR and director can delete candidates" ON candidates 
  FOR DELETE TO authenticated USING (is_hr());

-- 面试表策略：director和hr可查看和增删改
CREATE POLICY "HR and director can view interviews" ON interviews 
  FOR SELECT TO authenticated USING (is_hr());
CREATE POLICY "HR and director can insert interviews" ON interviews 
  FOR INSERT TO authenticated WITH CHECK (is_hr());
CREATE POLICY "HR and director can update interviews" ON interviews 
  FOR UPDATE TO authenticated USING (is_hr());
CREATE POLICY "HR and director can delete interviews" ON interviews 
  FOR DELETE TO authenticated USING (is_hr());

-- 用户角色表策略：director和hr可查看，仅director可增删改
CREATE POLICY "HR and director can view user_roles" ON user_roles 
  FOR SELECT TO authenticated USING (is_hr());
CREATE POLICY "Only director can insert user_roles" ON user_roles 
  FOR INSERT TO authenticated WITH CHECK (is_director());
CREATE POLICY "Only director can update user_roles" ON user_roles 
  FOR UPDATE TO authenticated USING (is_director());
CREATE POLICY "Only director can delete user_roles" ON user_roles 
  FOR DELETE TO authenticated USING (is_director());

-- 服务角色绕过所有RLS（后端API使用）
CREATE POLICY "Service role bypass jobs" ON jobs FOR ALL TO service_role 
  USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass candidates" ON candidates FOR ALL TO service_role 
  USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass interviews" ON interviews FOR ALL TO service_role 
  USING (true) WITH CHECK (true);
CREATE POLICY "Service role bypass user_roles" ON user_roles FOR ALL TO service_role 
  USING (true) WITH CHECK (true);
