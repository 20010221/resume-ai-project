-- 添加status字段到jobs表
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS status VARCHAR(20) DEFAULT 'online';

-- 更新现有记录为online状态
UPDATE jobs SET status = 'online' WHERE status IS NULL;

-- 添加索引优化查询
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
