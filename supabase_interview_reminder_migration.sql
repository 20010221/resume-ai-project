-- 面试提醒功能数据库迁移脚本
-- 请在 Supabase SQL Editor 中执行此脚本

-- ============================================
-- 1. interviews表新增面试状态与提醒相关字段
-- ============================================
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS interview_status VARCHAR(50) DEFAULT '待安排';
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS reminder_enabled BOOLEAN DEFAULT FALSE;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS reminder_date TIMESTAMP WITH TIME ZONE NULL;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS status_note TEXT NULL;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS available_time_note TEXT NULL;

COMMENT ON COLUMN interviews.interview_status IS '面试状态: 待安排/可安排备选/待定/其他';
COMMENT ON COLUMN interviews.reminder_enabled IS '是否开启提醒';
COMMENT ON COLUMN interviews.reminder_date IS '提醒时间';
COMMENT ON COLUMN interviews.status_note IS '状态备注';
COMMENT ON COLUMN interviews.available_time_note IS '可选时间说明';

-- ============================================
-- 2. 创建索引
-- ============================================
CREATE INDEX IF NOT EXISTS idx_interviews_reminder_date ON interviews(reminder_date) WHERE reminder_enabled = TRUE;
CREATE INDEX IF NOT EXISTS idx_interviews_status ON interviews(interview_status);

-- ============================================
-- 回滚脚本(注释形式)
-- ============================================
/*
-- 回滚脚本: 如需回滚, 依次执行以下语句

-- 1. 删除索引
DROP INDEX IF EXISTS idx_interviews_reminder_date;
DROP INDEX IF EXISTS idx_interviews_status;

-- 2. 删除interviews表新增字段
ALTER TABLE interviews DROP COLUMN IF EXISTS interview_status;
ALTER TABLE interviews DROP COLUMN IF EXISTS reminder_enabled;
ALTER TABLE interviews DROP COLUMN IF EXISTS reminder_date;
ALTER TABLE interviews DROP COLUMN IF EXISTS status_note;
ALTER TABLE interviews DROP COLUMN IF EXISTS available_time_note;
*/
