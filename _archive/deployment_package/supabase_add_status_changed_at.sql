-- 为candidates表添加status_changed_at字段
-- 请在Supabase SQL Editor中执行此语句

-- 添加字段
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS status_changed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP;

-- 为已有数据设置初始值（如果status已经是待淘汰，则设置status_changed_at为当前时间）
UPDATE candidates
SET status_changed_at = CURRENT_TIMESTAMP
WHERE status_changed_at IS NULL;

-- 创建索引以优化查询
CREATE INDEX IF NOT EXISTS idx_candidates_status_changed_at ON candidates(status_changed_at);