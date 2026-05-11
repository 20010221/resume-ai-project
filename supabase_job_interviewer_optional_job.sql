-- 岗位面试官管理 - job_id 允许为空迁移脚本
-- 请在 Supabase SQL Editor 中执行此脚本

-- ============================================
-- 修改 job_id 允许为空
-- ============================================
ALTER TABLE job_interviewers ALTER COLUMN job_id DROP NOT NULL;

-- 添加注释
COMMENT ON COLUMN job_interviewers.job_id IS '关联岗位ID，可为空表示未分配岗位';

-- ============================================
-- 回滚脚本(注释形式)
-- ============================================
/*
-- 回滚脚本: 如需回滚，执行以下语句

-- 注意：只有当表中没有 job_id 为 NULL 的记录时才能回滚
-- 先将 NULL 值更新为某个默认岗位ID
-- UPDATE job_interviewers SET job_id = 1 WHERE job_id IS NULL;

ALTER TABLE job_interviewers ALTER COLUMN job_id SET NOT NULL;
*/
