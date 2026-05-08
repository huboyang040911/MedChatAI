-- 添加 first_token_time 字段到 messages 表
-- 用于记录首token响应时间（秒）

ALTER TABLE messages 
ADD COLUMN first_token_time FLOAT NULL COMMENT '首token响应时间（秒）' 
AFTER images;

-- 说明：
-- 该字段用于记录AI回复的首token响应时间
-- 仅对 role='assistant' 的消息有效
-- NULL 表示该消息没有记录首token时间（如用户消息）
