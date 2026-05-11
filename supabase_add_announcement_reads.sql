-- 公告已读状态追踪表
CREATE TABLE IF NOT EXISTS announcement_reads (
    id BIGSERIAL PRIMARY KEY,
    announcement_id INTEGER NOT NULL REFERENCES announcements(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL,
    read_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(announcement_id, user_id)
);

-- 启用 RLS
ALTER TABLE announcement_reads ENABLE ROW LEVEL SECURITY;

-- RLS 策略：所有认证用户可读取
CREATE POLICY "Users can read announcement reads" ON announcement_reads
    FOR SELECT USING (true);

-- RLS 策略：认证用户可插入已读记录
CREATE POLICY "Authenticated users can insert reads" ON announcement_reads
    FOR INSERT WITH CHECK (true);

-- 索引优化
CREATE INDEX IF NOT EXISTS idx_announcement_reads_user_id ON announcement_reads(user_id);
CREATE INDEX IF NOT EXISTS idx_announcement_reads_announcement_id ON announcement_reads(announcement_id);

COMMENT ON TABLE announcement_reads IS '公告已读状态追踪表';
COMMENT ON COLUMN announcement_reads.announcement_id IS '公告ID';
COMMENT ON COLUMN announcement_reads.user_id IS '用户ID (Supabase Auth user_id)';
COMMENT ON COLUMN announcement_reads.read_at IS '已读时间';
