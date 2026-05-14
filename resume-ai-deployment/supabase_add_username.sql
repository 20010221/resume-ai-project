-- 用户名登录改造 - 数据库迁移脚本
-- 在 Supabase SQL Editor 中执行此脚本

-- 1. 添加 username 字段
ALTER TABLE user_roles ADD COLUMN IF NOT EXISTS username VARCHAR(50);

-- 2. 为现有用户生成默认用户名（基于邮箱前缀，转换为合法格式）
UPDATE user_roles 
SET username = LOWER(REGEXP_REPLACE(SPLIT_PART(email, '@', 1), '[^a-zA-Z0-9_]', '_', 'g'))
WHERE username IS NULL;

-- 3. 处理可能的重复用户名（添加数字后缀）
DO $$
DECLARE
    dup_record RECORD;
    counter INTEGER;
BEGIN
    FOR dup_record IN 
        SELECT username, COUNT(*) as cnt 
        FROM user_roles 
        GROUP BY username 
        HAVING COUNT(*) > 1
    LOOP
        counter := 1;
        FOR rec IN 
            SELECT id FROM user_roles WHERE username = dup_record.username ORDER BY created_at
        LOOP
            IF counter > 1 THEN
                UPDATE user_roles SET username = dup_record.username || counter::text WHERE id = rec.id;
            END IF;
            counter := counter + 1;
        END LOOP;
    END LOOP;
END $$;

-- 4. 设置 NOT NULL 约束
ALTER TABLE user_roles ALTER COLUMN username SET NOT NULL;

-- 5. 添加唯一约束
ALTER TABLE user_roles ADD CONSTRAINT uk_user_roles_username UNIQUE (username);

-- 6. 创建索引
CREATE INDEX IF NOT EXISTS idx_user_roles_username ON user_roles(username);

-- 7. 添加注释
COMMENT ON COLUMN user_roles.username IS '用户名，用于登录';

-- 8. 验证迁移结果
SELECT id, user_id, username, email, role FROM user_roles ORDER BY created_at;
