-- 修复 job_interviewers 表的 RLS 策略
-- 在 Supabase SQL Editor 中执行此脚本

-- 1. 启用 RLS
ALTER TABLE job_interviewers ENABLE ROW LEVEL SECURITY;

-- 2. 创建 authenticated 用户的访问策略
-- 所有认证用户可查看
CREATE POLICY "All authenticated can view job_interviewers" ON job_interviewers 
  FOR SELECT TO authenticated USING (true);

-- HR、总监、管理员可插入
CREATE POLICY "HR and director can insert job_interviewers" ON job_interviewers 
  FOR INSERT TO authenticated WITH CHECK (
    EXISTS (
      SELECT 1 FROM user_roles 
      WHERE user_id = auth.uid()::text 
      AND role IN ('director', 'hr', 'boss', 'admin')
    )
  );

-- HR、总监、管理员可更新
CREATE POLICY "HR and director can update job_interviewers" ON job_interviewers 
  FOR UPDATE TO authenticated USING (
    EXISTS (
      SELECT 1 FROM user_roles 
      WHERE user_id = auth.uid()::text 
      AND role IN ('director', 'hr', 'boss', 'admin')
    )
  );

-- HR、总监、管理员可删除
CREATE POLICY "HR and director can delete job_interviewers" ON job_interviewers 
  FOR DELETE TO authenticated USING (
    EXISTS (
      SELECT 1 FROM user_roles 
      WHERE user_id = auth.uid()::text 
      AND role IN ('director', 'hr', 'boss', 'admin')
    )
  );

-- 3. 关键：service_role 绕过策略（后端 API 使用）
CREATE POLICY "Service role bypass job_interviewers" ON job_interviewers 
  FOR ALL TO service_role USING (true) WITH CHECK (true);

-- 4. 验证策略创建成功
SELECT schemaname, tablename, policyname, permissive, roles, cmd 
FROM pg_policies 
WHERE tablename = 'job_interviewers';
