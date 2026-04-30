-- 添加管理员角色 - 数据库 RLS 函数更新
-- 在 Supabase SQL Editor 中执行此脚本

-- 更新 is_director() 函数，添加 admin 角色
CREATE OR REPLACE FUNCTION is_director()
RETURNS BOOLEAN AS $$
BEGIN
  RETURN EXISTS (
    SELECT 1 FROM user_roles
    WHERE user_id = auth.uid()::text
    AND role IN ('director', 'boss', 'admin')
  );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- 更新 is_hr() 函数，添加 admin 角色
CREATE OR REPLACE FUNCTION is_hr()
RETURNS BOOLEAN AS $$
BEGIN
  RETURN EXISTS (
    SELECT 1 FROM user_roles
    WHERE user_id = auth.uid()::text
    AND role IN ('director', 'hr', 'boss', 'admin')
  );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- 验证更新结果
SELECT routine_name, 'is_director' as func_type FROM information_schema.routines WHERE routine_name = 'is_director'
UNION ALL
SELECT routine_name, 'is_hr' as func_type FROM information_schema.routines WHERE routine_name = 'is_hr';
