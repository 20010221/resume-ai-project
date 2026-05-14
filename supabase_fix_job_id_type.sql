-- =============================================================================
-- 人才库 job_id 类型问题根本性修复 SQL
-- =============================================================================
-- 在 Supabase SQL Editor 中执行此脚本
-- 执行前请备份数据！
-- =============================================================================

-- =============================================================================
-- 步骤 1: 确认当前列类型
-- =============================================================================
-- 执行以下 SQL 查看 jobs 和 talent_pool 表的 job_id 列类型:
-- SELECT column_name, data_type, column_default
-- FROM information_schema.columns
-- WHERE table_name = 'jobs' AND column_name = 'id';

-- SELECT column_name, data_type, column_default
-- FROM information_schema.columns
-- WHERE table_name = 'talent_pool' AND column_name = 'job_id';

-- =============================================================================
-- 步骤 2: 根据实际类型选择修复方案
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 方案 A: 如果 jobs.id 是 integer/bigint，talent_pool.job_id 也是 integer
-- 执行以下 SQL 确保类型一致：
-- -----------------------------------------------------------------------------
ALTER TABLE talent_pool ALTER COLUMN job_id TYPE integer USING job_id::integer;

-- -----------------------------------------------------------------------------
-- 方案 B: 如果 jobs.id 是 uuid，但 talent_pool.job_id 期望是 integer
-- 需要先移除外键约束，修改类型，再重新添加约束
-- -----------------------------------------------------------------------------
/*
-- 1. 移除外键约束
ALTER TABLE talent_pool DROP CONSTRAINT IF EXISTS talent_pool_job_id_fkey;

-- 2. 删除索引
DROP INDEX IF EXISTS idx_talent_pool_job_id;

-- 3. 修改 job_id 类型为 uuid
ALTER TABLE talent_pool ALTER COLUMN job_id TYPE uuid USING job_id::uuid;

-- 4. 重新添加外键约束 (如果 jobs.id 确实是 uuid)
ALTER TABLE talent_pool ADD CONSTRAINT talent_pool_job_id_fkey
    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE SET NULL;

-- 5. 重新创建索引
CREATE INDEX idx_talent_pool_job_id ON talent_pool(job_id);
*/

-- =============================================================================
-- 步骤 3: 验证修复
-- =============================================================================
-- 重新测试 API 是否正常:
-- GET /api/talent-pool/?status=active
