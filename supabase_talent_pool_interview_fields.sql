-- ============================================
-- 人才库表增加面试评价字段迁移脚本
-- 请在 Supabase Dashboard -> SQL Editor 中执行
-- ============================================

-- 添加面试评价相关字段
ALTER TABLE talent_pool ADD COLUMN IF NOT EXISTS interview_feedback TEXT;
ALTER TABLE talent_pool ADD COLUMN IF NOT EXISTS hr_approval_comment TEXT;
ALTER TABLE talent_pool ADD COLUMN IF NOT EXISTS interviewer_approval_comment TEXT;
ALTER TABLE talent_pool ADD COLUMN IF NOT EXISTS boss_approval_comment TEXT;
ALTER TABLE talent_pool ADD COLUMN IF NOT EXISTS hired_at TIMESTAMP WITH TIME ZONE;

-- 验证迁移结果
SELECT 'Migration completed. Checking talent_pool table structure...' as status;

SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = 'talent_pool'
ORDER BY ordinal_position;
