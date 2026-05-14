CREATE TABLE IF NOT EXISTS jobs (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    salary_range TEXT DEFAULT '',
    description TEXT,
    requirements TEXT,
    department TEXT DEFAULT '',
    job_category TEXT DEFAULT '',
    experience TEXT DEFAULT '',
    education TEXT DEFAULT '',
    status TEXT DEFAULT 'online',
    interview_rounds TEXT DEFAULT 'initial_and_retest',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS candidates (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    job_category TEXT,
    job_id INTEGER REFERENCES jobs(id) ON DELETE SET NULL,
    resume_path TEXT,
    status TEXT DEFAULT '待筛选',
    read_status TEXT DEFAULT '未读',
    score FLOAT,
    education TEXT,
    major TEXT,
    work_years TEXT,
    skills TEXT,
    score_reason TEXT,
    score_highlights TEXT,
    score_concerns TEXT,
    recommendation TEXT,
    processing_status TEXT DEFAULT 'pending',
    status_changed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    hr_name TEXT,
    attachments JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS interviews (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    interviewer TEXT,
    interview_date TEXT,
    interview_type TEXT,
    feedback TEXT,
    result TEXT,
    rejection_reason TEXT,
    rejection_details TEXT,
    onboarding_date TEXT,
    approval_status TEXT,
    hr_name TEXT,
    hr_approved_by TEXT,
    hr_approved_at TIMESTAMP WITH TIME ZONE,
    hr_approval_comment TEXT,
    interviewer_approved_by TEXT,
    interviewer_approved_at TIMESTAMP WITH TIME ZONE,
    interviewer_approval_comment TEXT,
    boss_approved_by TEXT,
    boss_approved_at TIMESTAMP WITH TIME ZONE,
    boss_approval_comment TEXT,
    reminder_enabled BOOLEAN DEFAULT FALSE,
    reminder_date TEXT,
    hr_card_message_id TEXT,
    interviewer_card_message_id TEXT,
    boss_card_message_id TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_roles (
    id SERIAL PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,
    username TEXT UNIQUE,
    email TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL DEFAULT 'user',
    display_name TEXT,
    password_hash TEXT,
    password_salt TEXT,
    feishu_user_id TEXT,
    feishu_open_id TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS job_interviewers (
    id SERIAL PRIMARY KEY,
    job_id INTEGER REFERENCES jobs(id) ON DELETE SET NULL,
    interviewer_name TEXT NOT NULL,
    interviewer_type TEXT DEFAULT '初试面试官',
    is_default BOOLEAN DEFAULT FALSE,
    feishu_user_id TEXT,
    department TEXT,
    contact TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS announcements (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT,
    target_roles JSONB DEFAULT '[]',
    publish_time TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN DEFAULT TRUE,
    created_by TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE
);

CREATE TABLE IF NOT EXISTS announcement_reads (
    id SERIAL PRIMARY KEY,
    announcement_id INTEGER NOT NULL,
    user_id TEXT NOT NULL,
    read_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS talent_pool (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    category TEXT DEFAULT 'hiring_reserve',
    status TEXT DEFAULT 'active',
    job_id INTEGER,
    skills TEXT,
    score FLOAT,
    source_candidate_id INTEGER,
    notes TEXT,
    blacklist_reason TEXT,
    interview_feedback TEXT,
    hr_approval_comment TEXT,
    interviewer_approval_comment TEXT,
    boss_approval_comment TEXT,
    hired_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE
);

CREATE TABLE IF NOT EXISTS hrs (
    id SERIAL PRIMARY KEY,
    hr_name TEXT NOT NULL,
    feishu_user_id TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS hr_interviewers (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    department TEXT,
    contact TEXT,
    feishu_user_id TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE
);

CREATE TABLE IF NOT EXISTS upload_records (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER,
    file_name TEXT,
    file_type TEXT,
    file_size BIGINT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_candidates_status ON candidates(status);
CREATE INDEX IF NOT EXISTS idx_candidates_job_id ON candidates(job_id);
CREATE INDEX IF NOT EXISTS idx_candidates_created_at ON candidates(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_candidates_status_changed_at ON candidates(status_changed_at);
CREATE INDEX IF NOT EXISTS idx_interviews_candidate_id ON interviews(candidate_id);
CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_announcement_reads_announcement_id ON announcement_reads(announcement_id);
CREATE INDEX IF NOT EXISTS idx_announcement_reads_user_id ON announcement_reads(user_id);
CREATE INDEX IF NOT EXISTS idx_job_interviewers_job_id ON job_interviewers(job_id);
CREATE INDEX IF NOT EXISTS idx_upload_records_created_at ON upload_records(created_at);
