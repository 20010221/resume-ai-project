-- 面试官添加失败诊断脚本
-- 请在 Supabase SQL Editor 中执行以下诊断查询

-- ============================================
-- 1. 检查 hr_interviewers 表是否存在
-- ============================================
SELECT 
    table_name, 
    table_schema,
    table_type
FROM information_schema.tables 
WHERE table_name = 'hr_interviewers';

-- 预期结果: 应该有一行返回，table_name='hr_interviewers'
-- 如果没有结果，说明表不存在，需要执行迁移脚本

-- ============================================
-- 2. 检查表结构
-- ============================================
SELECT 
    column_name, 
    data_type, 
    is_nullable,
    column_default
FROM information_schema.columns 
WHERE table_name = 'hr_interviewers'
ORDER BY ordinal_position;

-- 预期结果: 应该包含 id, name, department, contact, feishu_user_id, is_active, created_at, updated_at 等列

-- ============================================
-- 3. 检查 RLS 状态
-- ============================================
SELECT 
    schemaname, 
    tablename, 
    rowsecurity 
FROM pg_tables 
WHERE tablename = 'hr_interviewers';

-- 预期结果: rowsecurity=true 表示 RLS 已启用

-- ============================================
-- 4. 检查 RLS 策略
-- ============================================
SELECT 
    policyname, 
    cmd, 
    permissive, 
    roles,
    qual,
    with_check
FROM pg_policies 
WHERE tablename = 'hr_interviewers';

-- 预期结果: 应该看到 5 个策略 (view, insert, update, delete, service_role_bypass)

-- ============================================
-- 5. 检查 is_hr() 函数是否存在
-- ============================================
SELECT 
    routine_name, 
    routine_type,
    data_type
FROM information_schema.routines 
WHERE routine_name IN ('is_hr', 'is_director');

-- 预期结果: 应该看到 is_hr 和 is_director 函数

-- ============================================
-- 6. 检查当前表数据
-- ============================================
SELECT COUNT(*) as total_rows FROM hr_interviewers;

-- ============================================
-- 7. 测试手动插入（验证写入权限）
-- ============================================
INSERT INTO hr_interviewers (name, department, contact, is_active) 
VALUES ('诊断测试用户', 'IT部门', 'test@example.com', TRUE);

-- 如果插入成功，查询刚插入的数据
SELECT * FROM hr_interviewers WHERE name = '诊断测试用户';

-- 清理测试数据
DELETE FROM hr_interviewers WHERE name = '诊断测试用户';

-- ============================================
-- 8. 检查 Supabase 服务角色密钥权限
-- ============================================
-- 如果使用 service_role key，应该能绕过 RLS
-- 在 Supabase 设置中检查: Settings -> API -> service_role key

-- ============================================
-- 修复方案（如果表不存在）
-- ============================================
-- 如果上述查询发现表不存在，请执行以下 SQL 创建表:

CREATE TABLE IF NOT EXISTS hr_interviewers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    department TEXT,
    contact TEXT,
    feishu_user_id VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_hr_interviewers_name ON hr_interviewers(name);
CREATE INDEX IF NOT EXISTS idx_hr_interviewers_department ON hr_interviewers(department);
CREATE INDEX IF NOT EXISTS idx_hr_interviewers_active ON hr_interviewers(is_active);

-- 启用 RLS
ALTER TABLE hr_interviewers ENABLE ROW LEVEL SECURITY;

-- 创建 RLS 策略
CREATE POLICY "Authenticated users can view hr_interviewers" ON hr_interviewers
    FOR SELECT TO authenticated USING (true);

CREATE POLICY "HR and director can insert hr_interviewers" ON hr_interviewers
    FOR INSERT TO authenticated WITH CHECK (is_hr());

CREATE POLICY "HR and director can update hr_interviewers" ON hr_interviewers
    FOR UPDATE TO authenticated USING (is_hr());

CREATE POLICY "HR and director can delete hr_interviewers" ON hr_interviewers
    FOR DELETE TO authenticated USING (is_hr());

-- 注意: Supabase 的 service_role key 会自动绕过 RLS，所以后端使用 service_role key 时不需要额外的 service_role 策略
