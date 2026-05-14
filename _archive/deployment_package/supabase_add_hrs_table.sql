-- HR表迁移脚本
-- 创建一个简单的HR列表，不区分岗位

-- 创建HR表
CREATE TABLE IF NOT EXISTS hrs (
    id SERIAL PRIMARY KEY,
    hr_name VARCHAR(100) NOT NULL,
    feishu_user_id VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 添加唯一约束，防止重复添加同名HR
CREATE UNIQUE INDEX IF NOT EXISTS idx_hrs_hr_name ON hrs(hr_name);

-- 添加注释
COMMENT ON TABLE hrs IS 'HR列表';
COMMENT ON COLUMN hrs.hr_name IS 'HR姓名';
COMMENT ON COLUMN hrs.feishu_user_id IS '飞书用户ID，用于发送卡片通知';
COMMENT ON COLUMN hrs.created_at IS '创建时间';

-- 启用RLS (Row Level Security)
ALTER TABLE hrs ENABLE ROW LEVEL SECURITY;

-- 删除已存在的策略（如果有）
DROP POLICY IF EXISTS "Allow read for all users" ON hrs;
DROP POLICY IF EXISTS "Allow insert for all users" ON hrs;
DROP POLICY IF EXISTS "Allow update for all users" ON hrs;
DROP POLICY IF EXISTS "Allow delete for all users" ON hrs;

-- 允许所有认证用户查看
CREATE POLICY "Allow read for all users" ON hrs
    FOR SELECT USING (true);

-- 允许所有认证用户插入
CREATE POLICY "Allow insert for all users" ON hrs
    FOR INSERT WITH CHECK (true);

-- 允许所有认证用户更新
CREATE POLICY "Allow update for all users" ON hrs
    FOR UPDATE USING (true);

-- 允许所有认证用户删除
CREATE POLICY "Allow delete for all users" ON hrs
    FOR DELETE USING (true);
