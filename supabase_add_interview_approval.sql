-- 面试多级审批工作流 - 数据库迁移脚本
-- 请在 Supabase SQL Editor 中执行此脚本

-- 审批状态：pending_hr / pending_director / pending_boss / approved / rejected / NULL
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS approval_status TEXT DEFAULT NULL;

-- HR审批记录
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS hr_approved_by TEXT;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS hr_approved_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS hr_approval_comment TEXT;

-- 总监/管理员审批记录
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS director_approved_by TEXT;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS director_approved_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS director_approval_comment TEXT;

-- 老板审批记录
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS boss_approved_by TEXT;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS boss_approved_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS boss_approval_comment TEXT;

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_interviews_approval_status ON interviews(approval_status);

-- user_roles 表新增飞书用户ID字段（用于定向推送通知）
ALTER TABLE user_roles ADD COLUMN IF NOT EXISTS feishu_user_id TEXT;
