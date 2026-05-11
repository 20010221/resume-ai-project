-- 面试官管理模块优化 - 数据迁移脚本
-- 执行前请先备份数据库！

-- ============================================
-- 步骤1: 检查hr_interviewers表是否有数据
-- ============================================
SELECT 
    'hr_interviewers表数据统计' as info,
    COUNT(*) as total_count,
    COUNT(CASE WHEN is_active = true THEN 1 END) as active_count
FROM hr_interviewers;

-- ============================================
-- 步骤2: 扩展job_interviewers表结构
-- ============================================
ALTER TABLE job_interviewers ADD COLUMN IF NOT EXISTS department TEXT;
ALTER TABLE job_interviewers ADD COLUMN IF NOT EXISTS contact TEXT;

-- 添加注释
COMMENT ON COLUMN job_interviewers.department IS '部门';
COMMENT ON COLUMN job_interviewers.contact IS '联系方式';

-- ============================================
-- 步骤3: 迁移hr_interviewers数据到job_interviewers表
-- ============================================
-- 只迁移在job_interviewers中不存在的面试官
INSERT INTO job_interviewers (job_id, interviewer_name, interviewer_type, feishu_user_id, department, contact, is_default)
SELECT 
    NULL as job_id,
    name as interviewer_name,
    '初试面试官' as interviewer_type,
    feishu_user_id,
    department,
    contact,
    false as is_default
FROM hr_interviewers
WHERE is_active = true
AND name NOT IN (
    SELECT DISTINCT interviewer_name FROM job_interviewers
);

-- ============================================
-- 步骤4: 验证迁移结果
-- ============================================
SELECT 
    '迁移后的job_interviewers表统计' as info,
    COUNT(*) as total_count,
    COUNT(CASE WHEN job_id IS NULL THEN 1 END) as no_job_count,
    COUNT(CASE WHEN job_id IS NOT NULL THEN 1 END) as with_job_count,
    COUNT(CASE WHEN department IS NOT NULL THEN 1 END) as with_department_count,
    COUNT(CASE WHEN contact IS NOT NULL THEN 1 END) as with_contact_count
FROM job_interviewers;

-- ============================================
-- 步骤5: 查看迁移的详细数据
-- ============================================
SELECT 
    id,
    job_id,
    interviewer_name,
    interviewer_type,
    department,
    contact,
    feishu_user_id
FROM job_interviewers
WHERE job_id IS NULL
ORDER BY created_at DESC;

-- ============================================
-- 回滚脚本（如需回滚，请执行以下语句）
-- ============================================
/*
-- 删除新添加的字段
ALTER TABLE job_interviewers DROP COLUMN IF EXISTS department;
ALTER TABLE job_interviewers DROP COLUMN IF EXISTS contact;

-- 删除迁移的数据（删除job_id为NULL且department不为空的记录）
DELETE FROM job_interviewers 
WHERE job_id IS NULL 
AND department IS NOT NULL;
*/
