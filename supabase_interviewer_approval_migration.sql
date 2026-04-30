-- 面试审批流程重构 - 数据库迁移脚本
-- 将"总监审批"改为"面试官审批"
-- 请在 Supabase SQL Editor 中执行此脚本

-- 1. 重命名 interviews 表中的总监审批字段为面试官审批字段
ALTER TABLE interviews RENAME COLUMN director_approved_by TO interviewer_approved_by;
ALTER TABLE interviews RENAME COLUMN director_approved_at TO interviewer_approved_at;
ALTER TABLE interviews RENAME COLUMN director_approval_comment TO interviewer_approval_comment;

-- 2. 添加HR姓名字段（记录安排面试的HR）
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS hr_name TEXT;

-- 3. 更新现有审批状态值
UPDATE interviews SET approval_status = 'pending_interviewer' WHERE approval_status = 'pending_director';

-- 4. 更新候选人状态值
UPDATE candidates SET status = '待面试官审批' WHERE status = '待总监审批';

-- 5. user_roles 表添加显示姓名和飞书用户ID字段
ALTER TABLE user_roles ADD COLUMN IF NOT EXISTS display_name TEXT;
ALTER TABLE user_roles ADD COLUMN IF NOT EXISTS feishu_user_id TEXT;

-- 6. 创建索引
CREATE INDEX IF NOT EXISTS idx_interviews_interviewer_approved_by ON interviews(interviewer_approved_by);
CREATE INDEX IF NOT EXISTS idx_user_roles_display_name ON user_roles(display_name);
CREATE INDEX IF NOT EXISTS idx_user_roles_feishu_user_id ON user_roles(feishu_user_id);
