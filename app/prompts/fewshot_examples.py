# Few-shot 示例库
# 每个示例包含：关键词（用于匹配）、用户的自然语言问题、对应的正确 SQL
FEWSHOT_EXAMPLES = [
    {
        "keywords": ["销售", "排名", "前"],
        "question": "上个月销售额排名前 10 的产品有哪些？",
        "sql": """
SELECT p.name as '商品名称', SUM(oi.subtotal) AS '销售额'
FROM order_items oi
JOIN products p ON oi.product_id = p.id
JOIN orders o ON oi.order_id = o.id
WHERE o.status = 4
  AND o.created_at >= DATE_FORMAT(DATE_SUB(CURDATE(), INTERVAL 1 MONTH), '%Y-%m-01')
  AND o.created_at < DATE_FORMAT(CURDATE(), '%Y-%m-01')
GROUP BY p.name
ORDER BY 销售额 DESC
"""
    },
    {
        "keywords": ["客户", "数量", "统计"],
        "question": "每个地区有多少客户？",
        "sql": """
SELECT region as '区域', COUNT(*) AS '数量'
FROM customers
GROUP BY region
ORDER BY 数量 DESC
"""
    },
    {
        "keywords": ["订单", "状态", "分布"],
        "question": "各状态的订单数量分布",
        "sql": """
SELECT
  CASE status
    WHEN 1 THEN '待付款'
    WHEN 2 THEN '已付款'
    WHEN 3 THEN '已发货'
    WHEN 4 THEN '已完成'
    WHEN 5 THEN '已取消'
  END AS '订单状态',
  COUNT(*) AS '订单数量'
FROM orders
GROUP BY status
ORDER BY 订单数量 DESC
"""
    },
    {
        "keywords": ["同比", "环比", "增长", "趋势"],
        "question": "最近 6 个月每月的订单金额趋势",
        "sql": """
SELECT
  DATE_FORMAT(paid_at, '%Y-%m') AS '时间',
  SUM(total_amount) AS '总金额'
FROM orders
WHERE status = 4
  AND paid_at >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)
GROUP BY DATE_FORMAT(paid_at, '%Y-%m')
ORDER BY 时间
"""
    },
    {
        "keywords": ["产品", "分类", "在售"],
        "question": "在售的商品信息（包含分类）",
        "sql": """
SELECT c.name as '分类名称', p.name as '商品名称', p.brand as '品牌', p.price as '售价'
FROM products p
JOIN categories c ON p.category_id = c.id
ORDER BY 售价 DESC
"""
    }
]


def select_fewshot_examples(question: str, max_examples) -> str:
    """根据用户问题选取最相关的 Few-shot 示例

    匹配逻辑：用户问题中包含示例关键词的，优先选取。
    如果都没有匹配到，返回前 max_examples 个通用示例。

    Args:
        question: 用户的自然语言问题
        max_examples: 最多返回几个示例
    """
    scored = []
    for example in FEWSHOT_EXAMPLES:
        # 计算匹配的关键词数量
        # sum里面是生成器表达式（用()包裹，列表推导式是用[]包裹，二者有区别。生成器表达式是用一个生成一个，更节省内存空间）
        match_count = sum(1 for kw in example["keywords"] if kw in question)
        scored.append((match_count, example))

    # 按匹配度排序，取前 N 个（匹配数为 0 的也保留，作为通用示例）
    scored.sort(key=lambda x: x[0], reverse=True)
    selected = [item[1] for item in scored[:max_examples] if item[0] > 0]

    # 如果没有匹配到任何示例，返回前 max_examples 个通用示例
    if not selected:
        selected = FEWSHOT_EXAMPLES[:max_examples]

    # 组装少案例提示词
    # 格式：
    # 示例1：
    # 用户问题：用户问题内容
    # SQL:
    # sql内容
    example_context = ""
    for index, example in enumerate(selected):
        example_context += f"示例{index + 1}：\n"
        example_context +=  f"用户问题：{example['question']}\n"
        example_context += f"SQL:\n{example['sql']}\n"

    return example_context
