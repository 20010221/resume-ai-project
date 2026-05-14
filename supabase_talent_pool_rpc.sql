-- =============================================================================
-- 人才库查询 RPC 函数 - 解决 Supabase 客户端类型推断问题
-- =============================================================================
-- 在 Supabase SQL Editor 中执行此脚本
-- =============================================================================

-- =============================================================================
-- 1. 创建获取人才库列表的 RPC 函数
-- =============================================================================
CREATE OR REPLACE FUNCTION get_talent_pool_list(
    p_category TEXT DEFAULT NULL,
    p_status TEXT DEFAULT NULL,
    p_job_id TEXT DEFAULT NULL,  -- 使用 TEXT 接收，然后转换
    p_skills TEXT DEFAULT NULL,
    p_score_min INTEGER DEFAULT NULL,
    p_score_max INTEGER DEFAULT NULL,
    p_name TEXT DEFAULT NULL
)
RETURNS TABLE (
    id INTEGER,
    name TEXT,
    email TEXT,
    phone TEXT,
    category TEXT,
    status TEXT,
    job_id INTEGER,
    skills TEXT,
    score INTEGER,
    source_candidate_id INTEGER,
    notes TEXT,
    blacklist_reason TEXT,
    interview_feedback TEXT,
    hr_approval_comment TEXT,
    interviewer_approval_comment TEXT,
    boss_approval_comment TEXT,
    hired_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    RETURN QUERY
    SELECT
        tp.id,
        tp.name,
        tp.email,
        tp.phone,
        tp.category,
        tp.status,
        tp.job_id,
        tp.skills,
        tp.score,
        tp.source_candidate_id,
        tp.notes,
        tp.blacklist_reason,
        tp.interview_feedback,
        tp.hr_approval_comment,
        tp.interviewer_approval_comment,
        tp.boss_approval_comment,
        tp.hired_at,
        tp.created_at,
        tp.updated_at
    FROM talent_pool tp
    WHERE
        (p_category IS NULL OR tp.category = p_category)
        AND (p_status IS NULL OR tp.status = p_status)
        AND (p_job_id IS NULL OR tp.job_id = p_job_id::INTEGER)
        AND (p_skills IS NULL OR tp.skills ILIKE '%' || p_skills || '%')
        AND (p_score_min IS NULL OR tp.score >= p_score_min)
        AND (p_score_max IS NULL OR tp.score <= p_score_max)
        AND (p_name IS NULL OR tp.name ILIKE '%' || p_name || '%')
    ORDER BY tp.created_at DESC;
END;
$$;

-- =============================================================================
-- 2. 授权给 authenticated 用户调用
-- =============================================================================
GRANT EXECUTE ON FUNCTION get_talent_pool_list TO authenticated;
GRANT EXECUTE ON FUNCTION get_talent_pool_list TO service_role;

-- =============================================================================
-- 3. 验证函数是否正常工作
-- =============================================================================
-- SELECT * FROM get_talent_pool_list(NULL, 'active', NULL, NULL, NULL, NULL, NULL);

-- =============================================================================
-- 回滚脚本
-- =============================================================================
/*
DROP FUNCTION IF EXISTS get_talent_pool_list(
    p_category TEXT,
    p_status TEXT,
    p_job_id TEXT,
    p_skills TEXT,
    p_score_min INTEGER,
    p_score_max INTEGER,
    p_name TEXT
);
*/
