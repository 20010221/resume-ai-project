-- 人才库表迁移脚本
-- 请在 Supabase SQL Editor 中执行此脚本

-- ============================================
-- 1. 创建 talent_pool 表
-- ============================================
CREATE TABLE IF NOT EXISTS talent_pool (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    category TEXT NOT NULL DEFAULT 'hiring_reserve',
    status TEXT NOT NULL DEFAULT 'active',
    job_id INTEGER REFERENCES jobs(id) ON DELETE SET NULL,
    skills TEXT,
    score INTEGER,
    source_candidate_id INTEGER REFERENCES candidates(id) ON DELETE SET NULL,
    notes TEXT,
    blacklist_reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT talent_pool_category_check CHECK (category IN ('hiring_reserve', 'outsource')),
    CONSTRAINT talent_pool_status_check CHECK (status IN ('active', 'blacklisted'))
);

-- ============================================
-- 2. 添加注释
-- ============================================
COMMENT ON TABLE talent_pool IS '人才库表';
COMMENT ON COLUMN talent_pool.name IS '姓名';
COMMENT ON COLUMN talent_pool.email IS '邮箱';
COMMENT ON COLUMN talent_pool.phone IS '电话';
COMMENT ON COLUMN talent_pool.category IS '分类: hiring_reserve=储备人才, outsource=外包人才';
COMMENT ON COLUMN talent_pool.status IS '状态: active=活跃, blacklisted=黑名单';
COMMENT ON COLUMN talent_pool.job_id IS '关联岗位ID';
COMMENT ON COLUMN talent_pool.skills IS '技能标签';
COMMENT ON COLUMN talent_pool.score IS '评分';
COMMENT ON COLUMN talent_pool.source_candidate_id IS '来源候选人ID';
COMMENT ON COLUMN talent_pool.notes IS '备注';
COMMENT ON COLUMN talent_pool.blacklist_reason IS '拉黑原因';
COMMENT ON COLUMN talent_pool.created_at IS '创建时间';
COMMENT ON COLUMN talent_pool.updated_at IS '更新时间';

-- ============================================
-- 3. 创建索引
-- ============================================
CREATE INDEX IF NOT EXISTS idx_talent_pool_category ON talent_pool(category);
CREATE INDEX IF NOT EXISTS idx_talent_pool_status ON talent_pool(status);
CREATE INDEX IF NOT EXISTS idx_talent_pool_job_id ON talent_pool(job_id);
CREATE INDEX IF NOT EXISTS idx_talent_pool_score ON talent_pool(score);

-- ============================================
-- 4. 启用 RLS (Row Level Security)
-- ============================================
ALTER TABLE talent_pool ENABLE ROW LEVEL SECURITY;

-- ============================================
-- 5. 创建 RLS 策略
-- ============================================

-- 删除已存在的策略（如果有）
DROP POLICY IF EXISTS "Service role full access on talent_pool" ON talent_pool;
DROP POLICY IF EXISTS "HR and director can view talent_pool" ON talent_pool;
DROP POLICY IF EXISTS "HR and director can insert talent_pool" ON talent_pool;
DROP POLICY IF EXISTS "HR and director can update talent_pool" ON talent_pool;
DROP POLICY IF EXISTS "HR and director can delete talent_pool" ON talent_pool;

-- service_role 完全访问
CREATE POLICY "Service role full access on talent_pool" ON talent_pool
    FOR ALL TO service_role USING (true) WITH CHECK (true);

-- HR/总监/老板可查看
CREATE POLICY "HR and director can view talent_pool" ON talent_pool
    FOR SELECT TO authenticated USING (is_hr() OR is_director());

-- HR/总监/老板可插入
CREATE POLICY "HR and director can insert talent_pool" ON talent_pool
    FOR INSERT TO authenticated WITH CHECK (is_hr() OR is_director());

-- HR/总监/老板可更新
CREATE POLICY "HR and director can update talent_pool" ON talent_pool
    FOR UPDATE TO authenticated USING (is_hr() OR is_director());

-- HR/总监/老板可删除
CREATE POLICY "HR and director can delete talent_pool" ON talent_pool
    FOR DELETE TO authenticated USING (is_hr() OR is_director());

-- ============================================
-- 6. 创建 updated_at 自动更新触发器
-- ============================================
CREATE OR REPLACE FUNCTION update_talent_pool_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trigger_talent_pool_updated_at ON talent_pool;
CREATE TRIGGER trigger_talent_pool_updated_at
    BEFORE UPDATE ON talent_pool
    FOR EACH ROW
    EXECUTE FUNCTION update_talent_pool_updated_at();

-- ============================================
-- 回滚脚本(注释形式)
-- ============================================
/*
-- 回滚脚本: 如需回滚, 依次执行以下语句

-- 删除触发器
DROP TRIGGER IF EXISTS trigger_talent_pool_updated_at ON talent_pool;
DROP FUNCTION IF EXISTS update_talent_pool_updated_at();

-- 删除 RLS 策略
DROP POLICY IF EXISTS "Service role full access on talent_pool" ON talent_pool;
DROP POLICY IF EXISTS "HR and director can view talent_pool" ON talent_pool;
DROP POLICY IF EXISTS "HR and director can insert talent_pool" ON talent_pool;
DROP POLICY IF EXISTS "HR and director can update talent_pool" ON talent_pool;
DROP POLICY IF EXISTS "HR and director can delete talent_pool" ON talent_pool;

-- 删除表
DROP TABLE IF EXISTS talent_pool CASCADE;
*/
