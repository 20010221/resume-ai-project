-- 上传记录表迁移脚本
-- 记录候选人简历/附件的上传历史，便于追踪文件来源和上传者
-- 请在 Supabase SQL Editor 中执行此脚本

-- ============================================
-- 1. 创建 upload_records 表
-- ============================================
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

-- ============================================
-- 2. 添加注释
-- ============================================
COMMENT ON TABLE upload_records IS '上传记录表，记录候选人简历/附件的上传历史';
COMMENT ON COLUMN upload_records.candidate_id IS '关联候选人ID，删除候选人时级联删除';
COMMENT ON COLUMN upload_records.candidate_name IS '候选人姓名';
COMMENT ON COLUMN upload_records.job_title IS '应聘岗位名称';
COMMENT ON COLUMN upload_records.file_name IS '文件名';
COMMENT ON COLUMN upload_records.file_type IS '文件MIME类型';
COMMENT ON COLUMN upload_records.file_size IS '文件大小(字节)';
COMMENT ON COLUMN upload_records.attachment_index IS '附件序号，对应解析时的附件索引';
COMMENT ON COLUMN upload_records.uploaded_by IS '上传者标识';
COMMENT ON COLUMN upload_records.created_at IS '上传时间';

-- ============================================
-- 3. 创建索引
-- ============================================
CREATE INDEX IF NOT EXISTS idx_upload_records_candidate_id ON upload_records(candidate_id);
CREATE INDEX IF NOT EXISTS idx_upload_records_created_at ON upload_records(created_at);

-- ============================================
-- 4. 启用 RLS (Row Level Security)
-- ============================================
ALTER TABLE upload_records ENABLE ROW LEVEL SECURITY;

-- ============================================
-- 5. 创建 RLS 策略
-- ============================================

-- 删除已存在的策略（如果有）
DROP POLICY IF EXISTS "Service role full access on upload_records" ON upload_records;
DROP POLICY IF EXISTS "Authenticated users can view upload_records" ON upload_records;
DROP POLICY IF EXISTS "Authenticated users can insert upload_records" ON upload_records;

-- service_role 完全访问
CREATE POLICY "Service role full access on upload_records" ON upload_records
    FOR ALL TO service_role USING (true) WITH CHECK (true);

-- 认证用户可查看
CREATE POLICY "Authenticated users can view upload_records" ON upload_records
    FOR SELECT TO authenticated USING (true);

-- 认证用户可插入
CREATE POLICY "Authenticated users can insert upload_records" ON upload_records
    FOR INSERT TO authenticated WITH CHECK (true);

-- ============================================
-- 回滚脚本(注释形式)
-- ============================================
/*
-- 回滚脚本: 如需回滚, 依次执行以下语句

-- 删除 RLS 策略
DROP POLICY IF EXISTS "Service role full access on upload_records" ON upload_records;
DROP POLICY IF EXISTS "Authenticated users can view upload_records" ON upload_records;
DROP POLICY IF EXISTS "Authenticated users can insert upload_records" ON upload_records;

-- 删除表
DROP TABLE IF EXISTS upload_records CASCADE;
*/
