-- ============================================
-- 合并迁移脚本 - 修复候选人数据不显示问题
-- 请在 Supabase Dashboard -> SQL Editor 中执行
-- ============================================

-- 1. 添加 hr_name 列到 candidates 表
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS hr_name TEXT;
CREATE INDEX IF NOT EXISTS idx_candidates_hr_name ON candidates(hr_name);

-- 2. 添加 attachments 列到 candidates 表
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS attachments JSONB DEFAULT '[]'::jsonb;

-- 3. 添加 status_changed_at 列到 candidates 表
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS status_changed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP;

-- 4. 创建 hrs 表
CREATE TABLE IF NOT EXISTS hrs (
    id SERIAL PRIMARY KEY,
    hr_name TEXT NOT NULL UNIQUE,
    feishu_user_id TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 5. 创建 job_interviewers 表
CREATE TABLE IF NOT EXISTS job_interviewers (
    id SERIAL PRIMARY KEY,
    job_id INTEGER REFERENCES jobs(id) ON DELETE CASCADE,
    interviewer_name TEXT NOT NULL,
    interviewer_type TEXT DEFAULT '初试面试官',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 6. 创建 upload_records 表
CREATE TABLE IF NOT EXISTS upload_records (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER REFERENCES candidates(id) ON DELETE CASCADE,
    candidate_name TEXT,
    job_title TEXT,
    file_name TEXT NOT NULL,
    file_type TEXT,
    file_size BIGINT,
    attachment_index INTEGER,
    uploaded_by TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 验证迁移结果
SELECT 'Migration completed. Checking table structure...' as status;

SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = 'candidates'
ORDER BY ordinal_position;
