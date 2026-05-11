-- ============================================
-- 为 candidates 表添加 hr_name 字段
-- 用于记录上传简历的HR姓名（持有人姓名）
-- ============================================

-- 添加 hr_name 字段
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS hr_name TEXT;

-- 创建索引（用于按HR筛选）
CREATE INDEX IF NOT EXISTS idx_candidates_hr_name ON candidates(hr_name);

-- 添加注释
COMMENT ON COLUMN candidates.hr_name IS '上传简历的HR姓名（持有人姓名）';
