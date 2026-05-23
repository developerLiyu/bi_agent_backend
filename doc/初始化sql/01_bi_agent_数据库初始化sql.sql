-- ================================建表================================

CREATE TABLE users (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    username VARCHAR(64) NOT NULL COMMENT '登录账号，唯一',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希值(bcrypt)',
    display_name VARCHAR(64) DEFAULT '' COMMENT '显示名称',
    role VARCHAR(16) NOT NULL DEFAULT 'user' COMMENT '角色: user=业务用户, admin=管理员',
    is_active TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用: 1=启用, 0=禁用',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY uk_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表';


CREATE TABLE data_sources (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    name VARCHAR(128) NOT NULL COMMENT '数据源名称，唯一',
    host VARCHAR(255) NOT NULL COMMENT '数据库主机地址',
    port INT NOT NULL DEFAULT 3306 COMMENT '数据库端口',
    db_name VARCHAR(128) NOT NULL COMMENT '数据库名称',
    db_user VARCHAR(128) NOT NULL COMMENT '数据库用户名',
    encrypted_password TEXT NOT NULL COMMENT 'AES加密后的数据库密码',
    connection_params JSON DEFAULT NULL COMMENT '额外连接参数，如 {"charset": "utf8mb4"}',
    description TEXT DEFAULT NULL COMMENT '数据源描述',
    created_by BIGINT NOT NULL COMMENT '创建者用户ID',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY uk_name (name),
    KEY idx_created_by (created_by)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='数据源配置表';


CREATE TABLE table_metadata (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    data_source_id BIGINT NOT NULL COMMENT '关联数据源ID',
    table_name VARCHAR(128) NOT NULL COMMENT '表名',
    table_comment VARCHAR(512) DEFAULT '' COMMENT '表注释',
    columns_json JSON NOT NULL COMMENT '列信息JSON数组，如 [{"name":"id","type":"bigint","comment":"主键","is_primary":true}]',
    row_count BIGINT DEFAULT 0 COMMENT '表行数',
    refreshed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '最近一次刷新时间',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    KEY idx_data_source (data_source_id),
    KEY idx_table_lookup (data_source_id, table_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='数据源表结构元数据';


CREATE TABLE conversations (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    user_id BIGINT NOT NULL COMMENT '用户ID',
    data_source_id BIGINT NOT NULL COMMENT '绑定的数据源ID',
    title VARCHAR(255) DEFAULT '新对话' COMMENT '对话标题',
    status VARCHAR(16) NOT NULL DEFAULT 'active' COMMENT '状态: active=进行中, archived=已归档',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    KEY idx_user_id (user_id),
    KEY idx_data_source (data_source_id),
    KEY idx_user_status (user_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='对话会话表';


CREATE TABLE messages (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    conversation_id BIGINT NOT NULL COMMENT '对话ID',
    role VARCHAR(16) NOT NULL COMMENT '角色: user=用户, assistant=AI',
    content TEXT NOT NULL COMMENT '消息正文',
    msg_type VARCHAR(32) NOT NULL DEFAULT 'text' COMMENT '消息类型: text=文本, sql_confirm=SQL确认, sql_result=查询结果, error=错误',
    metadata_json JSON DEFAULT NULL COMMENT '额外数据，如 {"sql": "SELECT ...", "chart_config": {...}, "result_preview": [...]}',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    KEY idx_conversation (conversation_id),
    KEY idx_conv_created (conversation_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='对话消息表';


CREATE TABLE query_history (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    conversation_id BIGINT NOT NULL COMMENT '对话ID',
    message_id BIGINT DEFAULT NULL COMMENT '关联的消息ID',
    sql_text TEXT NOT NULL COMMENT '执行的SQL文本',
    status VARCHAR(16) NOT NULL COMMENT '执行状态: success=成功, error=失败, timeout=超时',
    error_message TEXT DEFAULT NULL COMMENT '错误信息(如果失败)',
    result_summary TEXT DEFAULT NULL COMMENT '结果摘要: 列名+前5行+总行数',
    row_count INT DEFAULT 0 COMMENT '结果行数',
    execution_time_ms INT DEFAULT NULL COMMENT '执行耗时(毫秒)',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    KEY idx_conversation (conversation_id),
    KEY idx_message (message_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='查询历史记录表';


CREATE TABLE knowledge_documents (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    uploaded_by BIGINT NOT NULL COMMENT '上传者用户ID',
    file_name VARCHAR(255) NOT NULL COMMENT '原始文件名',
    file_path VARCHAR(512) NOT NULL COMMENT '服务器存储路径',
    file_size BIGINT DEFAULT 0 COMMENT '文件大小(字节)',
    file_type VARCHAR(16) NOT NULL COMMENT '文件类型: txt, md, pdf',
    status VARCHAR(16) NOT NULL DEFAULT 'processing' COMMENT '状态: processing=处理中, completed=已完成, failed=失败',
    chunk_count INT DEFAULT 0 COMMENT '分块数量',
    error_message TEXT DEFAULT NULL COMMENT '失败原因(如果失败)',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    KEY idx_uploaded_by (uploaded_by),
    KEY idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='知识库文档表';

-- ================================建表================================



-- ================================插入数据================================
USE bi_agent;

-- ============================================================
-- 模拟数据 - 用户与角色
-- 目标数据库: bi_agent
-- 前置条件: DDL 已执行 (04-数据库设计.md)
-- 参考来源: 04-数据库设计.md users 表
-- 说明: 密码统一为 123456 的 bcrypt 哈希值
-- ============================================================
-- 密码说明:
-- admin123 -> $2b$12$LJ3tFv2Jq1GzVtQ8hYwX0Oi8kP7N4cR5sT6uD2xF3aB9gH0jK1mWe
-- user123  -> $2b$12$Xk9mNp2Qr5StUvWxYz0AbCdEfGhIjKlMnOpQrStUvWxYz0AbCdEfGh
-- 实际使用时通过后端注册接口生成真实的 bcrypt 哈希
INSERT INTO users (id, username, password_hash, display_name, role, is_active) VALUES
(1, 'admin', '$2b$12$LJ3tFv2Jq1GzVtQ8hYwX0Oi8kP7N4cR5sT6uD2xF3aB9gH0jK1mWe', '系统管理员', 'admin', 1),
(2, 'zhangsan', '$2b$12$Xk9mNp2Qr5StUvWxYz0AbCdEfGhIjKlMnOpQrStUvWxYz0AbCdEfGh', '张三', 'user', 1),
(3, 'lisi', '$2b$12$Xk9mNp2Qr5StUvWxYz0AbCdEfGhIjKlMnOpQrStUvWxYz0AbCdEfGh', '李四', 'user', 1),
(4, 'wangwu', '$2b$12$Xk9mNp2Qr5StUvWxYz0AbCdEfGhIjKlMnOpQrStUvWxYz0AbCdEfGh', '王五', 'user', 1);


-- ============================================================
-- 模拟数据 - 数据源配置
-- 目标数据库: bi_agent
-- 前置条件: DDL 已执行 (04-数据库设计.md), 01-用户与角色.sql 已执行
-- 参考来源: 04-数据库设计.md data_sources 表
-- 说明: encrypted_password 字段存放的是 AES 加密后的密码
--       实际加密由后端 encryption.py 完成，此处用占位密文
-- ============================================================
-- 示例数据源：指向本机 bi_sample 数据库
-- 密码明文: bi_agent_pass_2024 (实际由后端加密)
INSERT INTO data_sources (id, name, host, port, db_name, db_user, encrypted_password, connection_params, description, created_by) VALUES
(1, '电商示例数据库', '127.0.0.1', 3306, 'bi_sample', 'bi_agent', 'AES_ENCRYPTED_PLACEHOLDER_BI_AGENT_PASS_2024', '{"charset": "utf8mb4"}', '电商业务示例数据库，包含商品、订单、客户等数据，用于演示 BI 查询', 1);


-- ============================================================
-- 模拟数据 - 对话会话与消息
-- 目标数据库: bi_agent
-- 前置条件: DDL 已执行, 01-用户与角色.sql 和 02-数据源配置.sql 已执行
-- 参考来源: 04-数据库设计.md conversations, messages, query_history 表
-- 说明: 模拟一次完整的多轮对话过程
-- ============================================================
-- 创建一个示例对话（用户 zhangsan 对 电商示例数据库 的对话）
INSERT INTO conversations (id, user_id, data_source_id, title, status) VALUES
(1, 2, 1, '电商销售分析', 'active');

-- 第一轮：用户提问
INSERT INTO messages (id, conversation_id, role, content, msg_type, metadata_json) VALUES
(1, 1, 'user', '上个月销售额最高的前5个商品是什么？', 'text', NULL);

-- 第一轮：AI 生成 SQL 等待确认
INSERT INTO messages (id, conversation_id, role, content, msg_type, metadata_json) VALUES
(2, 1, 'assistant', '我为您生成了以下 SQL 查询，请确认后执行：', 'sql_confirm',
'{"sql": "SELECT p.name AS 商品名称, c.name AS 分类, SUM(oi.subtotal) AS 销售额 FROM order_items oi JOIN orders o ON oi.order_id = o.id JOIN products p ON oi.product_id = p.id JOIN categories c ON p.category_id = c.id WHERE o.status = 4 AND o.created_at >= DATE_SUB(CURDATE(), INTERVAL 1 MONTH) GROUP BY p.id, p.name, c.name ORDER BY 销售额 DESC LIMIT 5"}');

-- 第一轮：查询结果
INSERT INTO messages (id, conversation_id, role, content, msg_type, metadata_json) VALUES
(3, 1, 'assistant', '查询结果如下，共 5 条记录：\n\n**销售额最高的前 5 个商品**：\n1. 苹果iPhone 15 Pro 256GB - ¥8,999\n2. 联想ThinkPad X1 Carbon Gen11 - ¥12,999\n3. 华为MateBook X Pro 2024 - ¥11,999\n4. 苹果MacBook Pro 14寸 M3 - ¥14,999\n5. OPPO Find X7 Ultra - ¥5,999\n\n从结果看，电子产品（尤其是手机和电脑）贡献了绝大部分销售额。', 'sql_result',
'{"sql": "SELECT p.name AS 商品名称, c.name AS 分类, SUM(oi.subtotal) AS 销售额 FROM order_items oi JOIN orders o ON oi.order_id = o.id JOIN products p ON oi.product_id = p.id JOIN categories c ON p.category_id = c.id WHERE o.status = 4 AND o.created_at >= DATE_SUB(CURDATE(), INTERVAL 1 MONTH) GROUP BY p.id, p.name, c.name ORDER BY 销售额 DESC LIMIT 5", "result_preview": [{"商品名称": "苹果MacBook Pro 14寸 M3", "分类": "电脑", "销售额": 14999.00}, {"商品名称": "联想ThinkPad X1 Carbon Gen11", "分类": "电脑", "销售额": 12999.00}, {"商品名称": "华为MateBook X Pro 2024", "分类": "电脑", "销售额": 11999.00}, {"商品名称": "苹果iPhone 15 Pro 256GB", "分类": "手机", "销售额": 8999.00}, {"商品名称": "OPPO Find X7 Ultra", "分类": "手机", "销售额": 5999.00}], "total_rows": 5, "chart_type": "bar"}');

-- 查询历史
INSERT INTO query_history (id, conversation_id, message_id, sql_text, status, result_summary, row_count, execution_time_ms) VALUES
(1, 1, 3, 'SELECT p.name AS 商品名称, c.name AS 分类, SUM(oi.subtotal) AS 销售额 FROM order_items oi JOIN orders o ON oi.order_id = o.id JOIN products p ON oi.product_id = p.id JOIN categories c ON p.category_id = c.id WHERE o.status = 4 AND o.created_at >= DATE_SUB(CURDATE(), INTERVAL 1 MONTH) GROUP BY p.id, p.name, c.name ORDER BY 销售额 DESC LIMIT 5', 'success', '列: 商品名称, 分类, 销售额; 前5行: MacBook Pro 14999, ThinkPad 12999, MateBook 11999, iPhone 8999, OPPO 5999; 总行数: 5', 5, 45);

-- 第二轮：用户追问
INSERT INTO messages (id, conversation_id, role, content, msg_type, metadata_json) VALUES
(4, 1, 'user', '按区域分组看看各区域的订单数量和总金额', 'text', NULL);

-- 第二轮：AI 生成 SQL
INSERT INTO messages (id, conversation_id, role, content, msg_type, metadata_json) VALUES
(5, 1, 'assistant', '根据您的追问，我生成了按区域分组的查询：', 'sql_confirm',
'{"sql": "SELECT region AS 区域, COUNT(*) AS 订单数量, SUM(total_amount) AS 总金额 FROM orders WHERE status = 4 GROUP BY region ORDER BY 总金额 DESC"}');

-- 第二轮：查询结果
INSERT INTO messages (id, conversation_id, role, content, msg_type, metadata_json) VALUES
(6, 1, 'assistant', '各区域销售情况如下：\n\n| 区域 | 订单数量 | 总金额 |\n|------|---------|--------|\n| 华东 | 5 | ¥31,175 |\n| 华南 | 2 | ¥8,298 |\n| 华北 | 2 | ¥13,398 |\n| 华中 | 1 | ¥648.90 |\n| 西南 | 1 | ¥7,898 |\n| 东北 | 1 | ¥1,398 |\n| 西北 | 1 | ¥69.90 |\n\n**分析**：华东地区是最大的销售区域，无论是订单数量还是金额都远超其他地区。华北地区虽然只有 2 笔订单，但客单价较高（主要是电脑类产品）。', 'sql_result',
'{"sql": "SELECT region AS 区域, COUNT(*) AS 订单数量, SUM(total_amount) AS 总金额 FROM orders WHERE status = 4 GROUP BY region ORDER BY 总金额 DESC", "result_preview": [{"区域": "华东", "订单数量": 5, "总金额": 31175.00}, {"区域": "华北", "订单数量": 2, "总金额": 13398.00}, {"区域": "西南", "订单数量": 1, "总金额": 7898.00}, {"区域": "华南", "订单数量": 2, "总金额": 8298.00}, {"区域": "东北", "订单数量": 1, "总金额": 1398.00}, {"区域": "华中", "订单数量": 1, "总金额": 648.90}, {"区域": "西北", "订单数量": 1, "总金额": 69.90}], "total_rows": 7, "chart_type": "bar"}');

-- 第二轮查询历史
INSERT INTO query_history (id, conversation_id, message_id, sql_text, status, result_summary, row_count, execution_time_ms) VALUES
(2, 1, 6, 'SELECT region AS 区域, COUNT(*) AS 订单数量, SUM(total_amount) AS 总金额 FROM orders WHERE status = 4 GROUP BY region ORDER BY 总金额 DESC', 'success', '列: 区域, 订单数量, 总金额; 前7行: 华东5笔31175, 华北2笔13398, 西南1笔7898, 华南2笔8298, 东北1笔1398, 华中1笔648.9, 西北1笔69.9; 总行数: 7', 7, 32);


commit;


-- ================================插入数据================================

