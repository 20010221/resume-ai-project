-- 处理重复用户名的迁移脚本
-- 在 Supabase SQL Editor 中执行此脚本

-- Step 1: 先查看有哪些重复的用户名
SELECT username, COUNT(*) as cnt
FROM user_roles
WHERE username IS NOT NULL
GROUP BY username
HAVING COUNT(*) > 1;

-- Step 2: 为重复的用户名添加数字后缀
DO $$
DECLARE
    dup_record RECORD;
    counter INTEGER;
BEGIN
    FOR dup_record IN
        SELECT username, COUNT(*) as cnt
        FROM user_roles
        WHERE username IS NOT NULL
        GROUP BY username
        HAVING COUNT(*) > 1
    LOOP
        counter := 1;
        FOR rec IN
            SELECT id, username FROM user_roles WHERE username = dup_record.username ORDER BY created_at
        LOOP
            IF counter > 1 THEN
                UPDATE user_roles SET username = dup_record.username || counter::text WHERE id = rec.id;
                RAISE NOTICE 'Renamed % to %', dup_record.username, dup_record.username || counter::text;
            END IF;
            counter := counter + 1;
        END LOOP;
    END LOOP;
END $$;

-- Step 3: 验证没有重复了
SELECT username, COUNT(*) as cnt
FROM user_roles
WHERE username IS NOT NULL
GROUP BY username
HAVING COUNT(*) > 1;

-- Step 4: 现在可以添加唯一约束了
ALTER TABLE user_roles ADD CONSTRAINT uk_user_roles_username UNIQUE (username);

-- Step 5: 创建索引
CREATE INDEX IF NOT EXISTS idx_user_roles_username ON user_roles(username);

-- Step 6: 查看最终结果
SELECT id, user_id, username, email, role FROM user_roles ORDER BY created_at;
