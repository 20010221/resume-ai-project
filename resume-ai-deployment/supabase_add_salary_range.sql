-- 为jobs表添加salary_range字段
-- 请在Supabase SQL Editor中执行此语句

ALTER TABLE jobs ADD COLUMN IF NOT EXISTS salary_range TEXT;

-- 可选：添加注释
COMMENT ON COLUMN jobs.salary_range IS '薪资范围，如：15K-25K 或 面议';