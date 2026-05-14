-- 简历重复检测功能 - 数据库迁移
-- 添加 file_hash 字段用于存储简历文件的SHA256哈希值

-- 1. 添加 file_hash 列
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS file_hash VARCHAR(64);

-- 2. 创建索引以加速重复检测查询
CREATE INDEX IF NOT EXISTS idx_candidates_file_hash ON candidates(file_hash);

-- 3. 添加注释（可选）
COMMENT ON COLUMN candidates.file_hash IS '简历文件的SHA256哈希值，用于重复检测';
