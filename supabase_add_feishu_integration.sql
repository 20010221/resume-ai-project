-- 飞书集成数据库迁移脚本
-- 用于添加飞书卡片消息ID字段，以便后续更新卡片状态

-- 为interviews表添加飞书卡片消息ID字段
-- 这些字段用于存储发送给HR、面试官、老板的审批卡片的消息ID
-- 方便在审批后更新卡片状态为"已处理"或"已驳回"

ALTER TABLE interviews 
ADD COLUMN IF NOT EXISTS hr_card_message_id VARCHAR(255);

ALTER TABLE interviews 
ADD COLUMN IF NOT EXISTS interviewer_card_message_id VARCHAR(255);

ALTER TABLE interviews 
ADD COLUMN IF NOT EXISTS boss_card_message_id VARCHAR(255);

-- 为user_roles表添加飞书open_id字段（如果尚未存在）
-- 用于将系统用户与飞书用户进行绑定
ALTER TABLE user_roles 
ADD COLUMN IF NOT EXISTS feishu_open_id VARCHAR(255);

-- 添加注释
COMMENT ON COLUMN interviews.hr_card_message_id IS '发送给HR审批的飞书卡片消息ID';
COMMENT ON COLUMN interviews.interviewer_card_message_id IS '发送给面试官审批的飞书卡片消息ID';
COMMENT ON COLUMN interviews.boss_card_message_id IS '发送给老板审批的飞书卡片消息ID';
COMMENT ON COLUMN user_roles.feishu_open_id IS '用户在飞书中的open_id，用于发送互动卡片通知';
