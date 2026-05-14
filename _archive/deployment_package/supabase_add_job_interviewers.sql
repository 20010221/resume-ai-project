-- 面试管理增强 - 岗位面试官关联表
-- 在 Supabase SQL Editor 中执行此脚本

-- 创建岗位面试官关联表
CREATE TABLE IF NOT EXISTS job_interviewers (
    id SERIAL PRIMARY KEY,
    job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    interviewer_name TEXT NOT NULL,
    is_default BOOLEAN DEFAULT FALSE,
    feishu_user_id TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(job_id, interviewer_name)
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_job_interviewers_job_id ON job_interviewers(job_id);
CREATE INDEX IF NOT EXISTS idx_job_interviewers_default ON job_interviewers(job_id, is_default);

-- 添加注释
COMMENT ON TABLE job_interviewers IS '岗位面试官关联表';
COMMENT ON COLUMN job_interviewers.job_id IS '关联岗位ID';
COMMENT ON COLUMN job_interviewers.interviewer_name IS '面试官姓名';
COMMENT ON COLUMN job_interviewers.is_default IS '是否为默认面试官';
COMMENT ON COLUMN job_interviewers.feishu_user_id IS '飞书用户ID（预留用于通知）';

-- 验证表创建成功
SELECT * FROM job_interviewers LIMIT 5;
