ALTER TABLE jobs ADD COLUMN IF NOT EXISTS interview_rounds TEXT DEFAULT 'initial_and_retest';

ALTER TABLE jobs ADD CONSTRAINT jobs_interview_rounds_check
  CHECK (interview_rounds IN ('only_initial', 'initial_and_retest'));

COMMENT ON COLUMN jobs.interview_rounds IS '面试轮次配置: only_initial=仅初试, initial_and_retest=初试+复试';
