-- 方案A：分离初试和复试记录 - 数据库迁移脚本
-- 请在 Supabase SQL Editor 中执行此脚本

-- ============================================
-- 0. 添加缺失的列（如果不存在）
-- ============================================
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS interviewers JSONB DEFAULT '[]'::jsonb;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS interview_status VARCHAR(50) DEFAULT '待安排';
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS reminder_enabled BOOLEAN DEFAULT FALSE;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS reminder_date TIMESTAMP WITH TIME ZONE NULL;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS status_note TEXT NULL;
ALTER TABLE interviews ADD COLUMN IF NOT EXISTS available_time_note TEXT NULL;

-- ============================================
-- 1. 为现有记录设置 interview_type 默认值
-- ============================================
UPDATE interviews SET interview_type = '初试' WHERE interview_type IS NULL OR interview_type = '';

-- ============================================
-- 2. 将 initial_interviewers 数据迁移到 interviewers
-- 对于初试记录：将 initial_interviewers 复制到 interviewers
-- ============================================
UPDATE interviews 
SET interviewers = initial_interviewers,
    interviewer = (
        SELECT string_agg(elem, '、')
        FROM jsonb_array_elements_text(initial_interviewers) AS elem
    )
WHERE initial_interviewers IS NOT NULL 
AND jsonb_array_length(initial_interviewers) > 0
AND (interviewers IS NULL OR interviewers = '[]'::jsonb OR jsonb_array_length(interviewers) = 0);

-- ============================================
-- 3. 为已有 retest_interviewers 数据的记录创建复试记录
-- 注意：此步骤需要谨慎执行，建议先备份数据
-- ============================================

-- 创建临时表存储需要拆分的复试记录
-- 仅处理有复试面试官且当前为初试类型的记录
DO $$
DECLARE
    rec RECORD;
    new_id INTEGER;
BEGIN
    FOR rec IN 
        SELECT id, candidate_id, hr_name, retest_interviewers, interview_date,
               interview_format, meeting_link, interview_status, reminder_enabled,
               reminder_date, status_note, available_time_note, confirmation_status,
               cancel_reason, created_at
        FROM interviews 
        WHERE retest_interviewers IS NOT NULL 
        AND jsonb_array_length(retest_interviewers) > 0
        AND interview_type = '初试'
    LOOP
        -- 插入复试记录
        INSERT INTO interviews (
            candidate_id, hr_name, interviewer, interviewers, 
            interview_date, interview_type, interview_format, meeting_link,
            interview_status, reminder_enabled, reminder_date, status_note, 
            available_time_note, confirmation_status, cancel_reason, created_at
        ) VALUES (
            rec.candidate_id,
            rec.hr_name,
            (SELECT string_agg(elem, '、') FROM jsonb_array_elements_text(rec.retest_interviewers) AS elem),
            rec.retest_interviewers,
            NULL,
            '复试',
            rec.interview_format,
            rec.meeting_link,
            '待安排',
            FALSE,
            NULL,
            NULL,
            NULL,
            '待确认',
            NULL,
            COALESCE(rec.created_at, NOW())
        ) RETURNING id INTO new_id;
        
        RAISE NOTICE 'Created retest interview record id=% for candidate_id=%', new_id, rec.candidate_id;
    END LOOP;
END $$;

-- ============================================
-- 4. 清理旧字段数据（可选，建议确认迁移成功后执行）
-- ============================================
-- UPDATE interviews SET initial_interviewers = NULL, retest_interviewers = NULL;

-- ============================================
-- 5. 删除不再需要的字段（在确认迁移成功后执行）
-- ============================================
-- ALTER TABLE interviews DROP COLUMN IF EXISTS initial_interviewers;
-- ALTER TABLE interviews DROP COLUMN IF EXISTS retest_interviewers;

-- ============================================
-- 回滚脚本(注释形式)
-- ============================================
/*
-- 回滚脚本: 如需回滚, 依次执行以下语句

-- 1. 删除创建的复试记录
DELETE FROM interviews WHERE interview_type = '复试' AND created_at > '2025-01-01';

-- 2. 恢复 initial_interviewers 和 retest_interviewers 字段（如果已删除）
-- ALTER TABLE interviews ADD COLUMN IF NOT EXISTS initial_interviewers JSONB DEFAULT '[]';
-- ALTER TABLE interviews ADD COLUMN IF NOT EXISTS retest_interviewers JSONB DEFAULT '[]';
*/
