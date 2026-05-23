-- ============================================================
-- 示例业务数据 - 电商场景
-- 目标数据库: bi_sample
-- 参考来源: 04-数据库设计.md, 03-技术栈说明.md
-- 说明: 这是模拟的电商业务数据，作为 BI-Agent 查询的目标数据库
-- ============================================================

USE bi_sample;

-- -----------------------------------------------------------
-- 商品分类表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS categories (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '分类ID',
    name VARCHAR(64) NOT NULL COMMENT '分类名称',
    parent_id BIGINT DEFAULT NULL COMMENT '父分类ID',
    level TINYINT NOT NULL DEFAULT 1 COMMENT '层级: 1=一级, 2=二级',
    is_active TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
    KEY idx_parent (parent_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品分类表';

INSERT INTO categories (id, name, parent_id, level) VALUES
(1, '电子产品', NULL, 1),
(2, '服装鞋帽', NULL, 1),
(3, '食品饮料', NULL, 1),
(4, '家居用品', NULL, 1),
(5, '手机', 1, 2),
(6, '电脑', 1, 2),
(7, '配件', 1, 2),
(8, '男装', 2, 2),
(9, '女装', 2, 2),
(10, '运动鞋', 2, 2),
(11, '零食', 3, 2),
(12, '饮料', 3, 2),
(13, '家具', 4, 2),
(14, '厨具', 4, 2);

-- -----------------------------------------------------------
-- 商品表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS products (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '商品ID',
    name VARCHAR(256) NOT NULL COMMENT '商品名称',
    category_id BIGINT NOT NULL COMMENT '分类ID',
    brand VARCHAR(64) DEFAULT '' COMMENT '品牌',
    price DECIMAL(10,2) NOT NULL COMMENT '售价',
    cost_price DECIMAL(10,2) DEFAULT NULL COMMENT '成本价',
    status TINYINT(1) NOT NULL DEFAULT 1 COMMENT '状态: 1=在售, 0=下架',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    KEY idx_category (category_id),
    KEY idx_status (status),
    KEY idx_price (price)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品表';

INSERT INTO products (id, name, category_id, brand, price, cost_price, status) VALUES
(1, '小米14 Pro 5G手机 12+256GB', 5, '小米', 4999.00, 3500.00, 1),
(2, '华为Mate 60 Pro 12+512GB', 5, '华为', 6999.00, 4800.00, 1),
(3, '苹果iPhone 15 Pro 256GB', 5, '苹果', 8999.00, 6200.00, 1),
(4, 'OPPO Find X7 Ultra 16+256GB', 5, 'OPPO', 5999.00, 4100.00, 1),
(5, 'vivo X100 Pro 12+256GB', 5, 'vivo', 4999.00, 3400.00, 1),
(6, '联想ThinkPad X1 Carbon Gen11', 6, '联想', 12999.00, 9500.00, 1),
(7, '华为MateBook X Pro 2024', 6, '华为', 11999.00, 8800.00, 1),
(8, '苹果MacBook Pro 14寸 M3', 6, '苹果', 14999.00, 10500.00, 1),
(9, '戴尔XPS 15 9530', 6, '戴尔', 10999.00, 7800.00, 1),
(10, 'AirPods Pro 2代', 7, '苹果', 1899.00, 1100.00, 1),
(11, '华为FreeBuds Pro 3', 7, '华为', 1199.00, 650.00, 1),
(12, '小米降噪耳机FlipBuds Pro', 7, '小米', 799.00, 420.00, 1),
(13, '优衣库男装圆领T恤', 8, '优衣库', 79.00, 28.00, 1),
(14, 'Nike Dri-FIT 男式运动T恤', 8, 'Nike', 299.00, 95.00, 1),
(15, 'Levi''s 501经典直筒牛仔裤', 8, 'Levi''s', 599.00, 210.00, 1),
(16, '优衣库女装法兰绒衬衫', 9, '优衣库', 149.00, 52.00, 1),
(17, 'ZARA女装针织连衣裙', 9, 'ZARA', 399.00, 130.00, 1),
(18, 'Nike Air Max 270 运动鞋', 10, 'Nike', 1099.00, 450.00, 1),
(19, 'Adidas Ultraboost 23', 10, 'Adidas', 1299.00, 520.00, 1),
(20, '三只松鼠混合坚果750g', 11, '三只松鼠', 69.90, 32.00, 1),
(21, '良品铺子猪肉脯200g', 11, '良品铺子', 29.90, 12.00, 1),
(22, '百事可乐330ml*24罐', 12, '百事', 49.90, 28.00, 1),
(23, '农夫山泉550ml*24瓶', 12, '农夫山泉', 29.90, 14.00, 1),
(24, '全友家居布艺沙发', 13, '全友', 2999.00, 1600.00, 1),
(25, '苏泊尔不粘炒锅32cm', 14, '苏泊尔', 199.00, 78.00, 1);

-- -----------------------------------------------------------
-- 客户表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS customers (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '客户ID',
    name VARCHAR(64) NOT NULL COMMENT '客户姓名',
    phone VARCHAR(20) DEFAULT '' COMMENT '手机号',
    region VARCHAR(32) NOT NULL COMMENT '所在区域: 华东/华南/华北/华中/西南/西北/东北',
    level VARCHAR(16) NOT NULL DEFAULT '普通' COMMENT '会员等级: 普通/银卡/金卡/钻石',
    registered_at DATETIME NOT NULL COMMENT '注册时间',
    KEY idx_region (region),
    KEY idx_level (level)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='客户表';

INSERT INTO customers (id, name, phone, region, level, registered_at) VALUES
(1, '张三', '13800138001', '华东', '金卡', '2024-01-15 10:30:00'),
(2, '李四', '13800138002', '华北', '银卡', '2024-02-20 14:15:00'),
(3, '王五', '13800138003', '华南', '钻石', '2023-11-08 09:00:00'),
(4, '赵六', '13800138004', '华中', '普通', '2024-03-01 16:45:00'),
(5, '钱七', '13800138005', '西南', '金卡', '2024-01-25 11:20:00'),
(6, '孙八', '13800138006', '华东', '银卡', '2024-04-10 08:30:00'),
(7, '周九', '13800138007', '西北', '普通', '2024-02-14 13:00:00'),
(8, '吴十', '13800138008', '东北', '金卡', '2023-12-05 10:00:00'),
(9, '郑十一', '13800138009', '华东', '钻石', '2023-10-20 15:30:00'),
(10, '陈十二', '13800138010', '华南', '银卡', '2024-03-18 09:45:00');

-- -----------------------------------------------------------
-- 订单表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '订单ID',
    order_no VARCHAR(32) NOT NULL COMMENT '订单编号',
    customer_id BIGINT NOT NULL COMMENT '客户ID',
    status TINYINT NOT NULL COMMENT '状态: 1=待付款, 2=已付款, 3=已发货, 4=已完成, 5=已取消',
    total_amount DECIMAL(12,2) NOT NULL COMMENT '订单金额',
    payment_method VARCHAR(16) DEFAULT '' COMMENT '支付方式: 支付宝/微信/银行卡',
    region VARCHAR(32) NOT NULL COMMENT '收货区域',
    created_at DATETIME NOT NULL COMMENT '下单时间',
    paid_at DATETIME DEFAULT NULL COMMENT '付款时间',
    KEY idx_customer (customer_id),
    KEY idx_status (status),
    KEY idx_created (created_at),
    KEY idx_region (region)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单表';

INSERT INTO orders (id, order_no, customer_id, status, total_amount, payment_method, region, created_at, paid_at) VALUES
(1, 'ORD2024030001', 1, 4, 4999.00, '支付宝', '华东', '2024-03-01 10:30:00', '2024-03-01 10:31:00'),
(2, 'ORD2024030002', 2, 4, 12999.00, '微信', '华北', '2024-03-02 14:20:00', '2024-03-02 14:22:00'),
(3, 'ORD2024030003', 3, 4, 21998.00, '支付宝', '华南', '2024-03-03 09:15:00', '2024-03-03 09:16:00'),
(4, 'ORD2024030004', 4, 4, 599.00, '微信', '华中', '2024-03-04 16:50:00', '2024-03-04 16:52:00'),
(5, 'ORD2024030005', 5, 4, 1899.00, '银行卡', '西南', '2024-03-05 11:25:00', '2024-03-05 11:27:00'),
(6, 'ORD2024030006', 1, 4, 2999.00, '支付宝', '华东', '2024-03-08 10:00:00', '2024-03-08 10:02:00'),
(7, 'ORD2024030007', 6, 4, 14999.00, '微信', '华东', '2024-03-10 08:35:00', '2024-03-10 08:37:00'),
(8, 'ORD2024030008', 7, 4, 69.90, '微信', '西北', '2024-03-12 13:10:00', '2024-03-12 13:12:00'),
(9, 'ORD2024030009', 8, 4, 1099.00, '支付宝', '东北', '2024-03-15 10:05:00', '2024-03-15 10:06:00'),
(10, 'ORD2024030010', 9, 4, 8999.00, '支付宝', '华东', '2024-03-18 15:35:00', '2024-03-18 15:36:00'),
(11, 'ORD2024040001', 3, 4, 6999.00, '微信', '华南', '2024-04-01 09:20:00', '2024-04-01 09:21:00'),
(12, 'ORD2024040002', 1, 4, 79.00, '支付宝', '华东', '2024-04-02 11:00:00', '2024-04-02 11:01:00'),
(13, 'ORD2024040003', 10, 4, 1299.00, '微信', '华南', '2024-04-03 14:30:00', '2024-04-03 14:32:00'),
(14, 'ORD2024040004', 5, 4, 5999.00, '银行卡', '西南', '2024-04-05 10:15:00', '2024-04-05 10:17:00'),
(15, 'ORD2024040005', 2, 4, 399.00, '微信', '华北', '2024-04-08 16:00:00', '2024-04-08 16:01:00'),
(16, 'ORD2024040006', 9, 4, 199.00, '支付宝', '华东', '2024-04-10 09:45:00', '2024-04-10 09:46:00'),
(17, 'ORD2024040007', 6, 4, 6999.00, '支付宝', '华东', '2024-04-12 08:20:00', '2024-04-12 08:22:00'),
(18, 'ORD2024040008', 4, 4, 49.90, '微信', '华中', '2024-04-15 13:30:00', '2024-04-15 13:31:00'),
(19, 'ORD2024040009', 8, 4, 299.00, '支付宝', '东北', '2024-04-18 10:10:00', '2024-04-18 10:11:00'),
(20, 'ORD2024040010', 7, 5, 5999.00, '微信', '西北', '2024-04-20 11:00:00', NULL);

-- -----------------------------------------------------------
-- 订单明细表
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS order_items (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '明细ID',
    order_id BIGINT NOT NULL COMMENT '订单ID',
    product_id BIGINT NOT NULL COMMENT '商品ID',
    quantity INT NOT NULL DEFAULT 1 COMMENT '数量',
    unit_price DECIMAL(10,2) NOT NULL COMMENT '单价',
    subtotal DECIMAL(12,2) NOT NULL COMMENT '小计',
    KEY idx_order (order_id),
    KEY idx_product (product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单明细表';

INSERT INTO order_items (id, order_id, product_id, quantity, unit_price, subtotal) VALUES
(1, 1, 1, 1, 4999.00, 4999.00),
(2, 2, 6, 1, 12999.00, 12999.00),
(3, 3, 3, 1, 8999.00, 8999.00),
(4, 3, 10, 1, 1899.00, 1899.00),
(5, 3, 11, 1, 1199.00, 1199.00),
(6, 4, 15, 1, 599.00, 599.00),
(7, 5, 10, 1, 1899.00, 1899.00),
(8, 6, 24, 1, 2999.00, 2999.00),
(9, 7, 8, 1, 14999.00, 14999.00),
(10, 8, 20, 1, 69.90, 69.90),
(11, 9, 18, 1, 1099.00, 1099.00),
(12, 10, 3, 1, 8999.00, 8999.00),
(13, 11, 2, 1, 6999.00, 6999.00),
(14, 12, 13, 1, 79.00, 79.00),
(15, 13, 19, 1, 1299.00, 1299.00),
(16, 14, 4, 1, 5999.00, 5999.00),
(17, 15, 17, 1, 399.00, 399.00),
(18, 16, 25, 1, 199.00, 199.00),
(19, 17, 2, 1, 6999.00, 6999.00),
(20, 18, 22, 1, 49.90, 49.90),
(21, 19, 14, 1, 299.00, 299.00),
(22, 20, 7, 1, 11999.00, 11999.00),
(23, 20, 9, 1, 5999.00, 5999.00);

commit;
