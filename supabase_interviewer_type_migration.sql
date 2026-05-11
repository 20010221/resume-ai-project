-- 面试官管理改造 - 数据库迁移脚本
-- 请在 Supabase SQL Editor 中执行此脚本

-- ============================================
-- 1. job_interviewers 表新增 interviewer_type 字段
-- ============================================
ALTER TABLE job_interviewers ADD COLUMN IF NOT EXISTS interviewer_type VARCHAR(20) DEFAULT '初试面试官';

-- 数据迁移：将 is_default=true 的记录设为初试面试官，is_default=false 的也设为初试面试官（默认值）
UPDATE job_interviewers SET interviewer_type = '初试面试官' WHERE interviewer_type IS NULL OR interviewer_type = '';

-- 修改唯一约束：同一岗位+同一面试官+同一类型 才唯一（允许同一面试官在同一岗位既是初试又是复试）
ALTER TABLE job_interviewers DROP CONSTRAINT IF EXISTS job_interviewers_job_id_interviewer_name_key;
CREATE UNIQUE INDEX IF NOT EXISTS idx_job_interviewers_unique ON job_interviewers(job_id, interviewer_name, interviewer_type);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_job_interviewers_type ON job_interviewers(job_id, interviewer_type);

-- 添加注释
COMMENT ON COLUMN job_interviewers.interviewer_type IS '面试官类型: 初试面试官/复试面试官';

-- ============================================
-- 2. interviews 表新增 initial_interviewers 和 retest_interviewers 字段
-- ============================================
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS initial_interviewers JSONB DEFAULT '[]';
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS retest_interviewers JSONB DEFAULT '[]';

-- 数据迁移：将现有 interviewer 数据（用"、"分隔的字符串）迁移到 initial_interviewers
-- 将 "张三、李四" 转换为 ["张三", "李四"]
UPDATE interviews 
SET initial_interviewers = (
    CASE 
        WHEN interviewer IS NOT NULL AND interviewer != '' THEN
            (SELECT jsonb_agg(TRIM(unnest)) FROM unnest(string_to_array(interviewer, '、')))
        ELSE '[]'::jsonb
    END
)
WHERE initial_interviewers = '[]'::jsonb AND interviewer IS NOT NULL AND interviewer != '';

-- 添加注释
COMMENT ON COLUMN interviews.initial_interviewers IS '初试面试官列表';
COMMENT ON COLUMN interviews.retest_interviewers IS '复试面试官列表';

-- ============================================
-- 回滚脚本(注释形式)
-- ============================================
/*
-- 回滚脚本: 如需回滚, 依次执行以下语句

-- 1. 删除 interviews 表新增字段
ALTER TABLE interviews DROP COLUMN IF EXISTS initial_interviewers;
ALTER TABLE interviews DROP COLUMN IF EXISTS retest_interviewers;

-- 2. 删除 job_interviewers 表新增字段和索引
DROP INDEX IF EXISTS idx_job_interviewers_type;
DROP INDEX IF EXISTS idx_job_interviewers_unique;
ALTER TABLE job_interviewers DROP COLUMN IF EXISTS interviewer_type;

-- 3. 恢复原唯一约束
ALTER TABLE job_interviewers ADD CONSTRAINT job_interviewers_job_id_interviewer_name_key UNIQUE(job_id, interviewer_name);
*/
