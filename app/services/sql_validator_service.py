import re
import sqlparse
from sqlparse.sql import IdentifierList, Identifier, Where, Parenthesis
from sqlparse.tokens import Keyword, DML, DDL

from app.config import settings

# ---- 第一层：正则黑名单 ----

# 危险 SQL 关键字黑名单
# 这些关键字不应出现在 SELECT 查询中
DANGEROUS_PATTERNS = [
    (r"\bDROP\b", "包含 DROP 操作，不允许删除表"),
    (r"\bDELETE\b", "包含 DELETE 操作，不允许删除数据"),
    (r"\bINSERT\b", "包含 INSERT 操作，不允许插入数据"),
    (r"\bUPDATE\b", "包含 UPDATE 操作，不允许修改数据"),
    (r"\bALTER\b", "包含 ALTER 操作，不允许修改表结构"),
    (r"\bTRUNCATE\b", "包含 TRUNCATE 操作，不允许清空表"),
    (r"\bCREATE\b", "包含 CREATE 操作，不允许创建对象"),
    (r"\bGRANT\b", "包含 GRANT 操作，不允许授权"),
    (r"\bREVOKE\b", "包含 REVOKE 操作，不允许撤销权限"),
    (r"\bEXEC\b", "包含 EXEC 操作，不允许执行存储过程"),
    (r"\bEXECUTE\b", "包含 EXECUTE 操作，不允许执行存储过程"),
    (r"\bCALL\b", "包含 CALL 操作，不允许调用存储过程"),
    (r"\bINTO\s+OUTFILE\b", "包含 INTO OUTFILE，不允许导出文件"),
    (r"\bINTO\s+DUMPFILE\b", "包含 INTO DUMPFILE，不允许导出文件"),
    (r"\bLOAD_FILE\b", "包含 LOAD_FILE，不允许读取文件"),
    (r"\bINFORMATION_SCHEMA\b", "包含 INFORMATION_SCHEMA 访问，不允许查询元数据"),
    (r"\bSHUTDOWN\b", "包含 SHUTDOWN 操作"),
    (r"\bKILL\b", "包含 KILL 操作"),
    (r";\s*\w", "包含多条 SQL 语句（分号后有内容），不允许执行多条语句"),
]


def check_blacklist(sql: str) -> tuple[bool, str]:
    """第一层校验：正则黑名单检查

    用正则表达式检查 SQL 中是否包含危险关键字。
    这是第一道防线，简单但快速。

    Args:
        sql: 待检查的 SQL 文本

    Returns:
        (is_safe, reason) - 安全校验结果和拒绝原因
    """
    sql_upper = sql.upper()

    for pattern, reason in DANGEROUS_PATTERNS:
        if re.search(pattern, sql_upper):
            return False, reason

    return True, ""


# ---- 第二层：SQL 解析器 AST 校验 ----

def check_sql_type(sql: str) -> tuple[bool, str]:
    """第二层校验：用 sqlparse 解析 SQL 语句类型

    将 SQL 解析为 AST（抽象语法树），检查所有语句是否为 SELECT。
    这比正则更准确，能识别一些正则漏掉的情况，
    比如 SQL 中的注释或字符串中包含危险关键字。

    Args:
        sql: 待检查的 SQL 文本

    Returns:
        (is_safe, reason)
    """
    try:
        # sqlparse.parse 可以处理多条 SQL（分号分隔）
        statements = sqlparse.parse(sql)
    except Exception:
        return False, "SQL 语法无法解析"

    if not statements:
        return False, "SQL 内容为空"

    for stmt in statements:
        # 获取语句的第一个有意义的 token
        first_keyword = None
        for token in stmt.flatten():
            if token.ttype in (DML, DDL, Keyword):
                first_keyword = token.normalized.upper()
                break

        if first_keyword is None:
            return False, "无法识别 SQL 语句类型"

        if first_keyword != "SELECT":
            return False, f"不允许执行 {first_keyword} 类型的语句，只允许 SELECT 查询"

    return True, ""


# ---- 第三层：子查询深度检测 ----

def check_subquery_depth(sql: str, max_depth: int = settings.SQL_MAX_DEPTH) -> tuple[bool, str]:
    """第三层校验：检查子查询嵌套深度

    过于复杂的子查询可能导致数据库性能问题（长时间占用资源）。
    限制最大嵌套层数。

    Args:
        sql: 待检查的 SQL 文本
        max_depth: 允许的最大嵌套层数

    Returns:
        (is_safe, reason)
    """
    depth = _count_parenthesis_depth(sql)
    if depth > max_depth:
        return False, f"子查询嵌套层数（{depth}）超过限制（{max_depth}），请简化查询"

    return True, ""


def _count_parenthesis_depth(sql: str) -> int:
    """计算 SQL 中子查询的最大嵌套深度

    通过解析括号内的内容，只统计包含 SELECT 关键字的括号层级。
    这样可以避免将函数调用（如 DATE_FORMAT(...)）误判为子查询。
    """
    # 使用递归方式计算子查询深度
    return _calculate_subquery_depth(sql.upper(), 0, 0)[0]


def _calculate_subquery_depth(sql_upper: str, start: int, current_depth: int) -> tuple[int, int]:
    """递归计算子查询深度

    Args:
        sql_upper: 大写的 SQL 字符串
        start: 开始解析的位置
        current_depth: 当前嵌套深度

    Returns:
        (max_depth, end_position) - 最大深度和结束位置
    """
    max_depth = current_depth
    i = start
    length = len(sql_upper)

    while i < length:
        char = sql_upper[i]

        # 跳过字符串内容
        if char in ("'", '"'):
            quote_char = char
            i += 1
            while i < length and sql_upper[i] != quote_char:
                if sql_upper[i] == '\\' and i + 1 < length:
                    i += 2  # 跳过转义字符
                else:
                    i += 1
            i += 1  # 跳过结束引号
            continue

        # 遇到左括号
        if char == '(':
            # 找到匹配的右括号
            paren_start = i
            paren_count = 1
            j = i + 1

            while j < length and paren_count > 0:
                if sql_upper[j] == '(':
                    paren_count += 1
                elif sql_upper[j] == ')':
                    paren_count -= 1
                elif sql_upper[j] in ("'", '"'):
                    # 跳过括号内的字符串
                    quote_char = sql_upper[j]
                    j += 1
                    while j < length and sql_upper[j] != quote_char:
                        if sql_upper[j] == '\\' and j + 1 < length:
                            j += 2
                        else:
                            j += 1
                j += 1

            # 提取括号内的内容
            content = sql_upper[paren_start + 1:j - 1].strip()

            # 检查是否包含 SELECT 关键字（判断是否为子查询）
            if re.search(r'\bSELECT\b', content):
                # 这是子查询，递归计算深度
                sub_depth, _ = _calculate_subquery_depth(content, 0, current_depth + 1)
                max_depth = max(max_depth, sub_depth)
            else:
                # 不是子查询（可能是函数调用），继续递归查找内部是否有子查询
                sub_depth, _ = _calculate_subquery_depth(content, 0, current_depth)
                max_depth = max(max_depth, sub_depth)

            i = j
        else:
            i += 1

    return max_depth, i


# ---- 第四层：结果行数限制 ----

def ensure_limit(sql: str, default_limit: int = 1000) -> str:
    """确保 SQL 有 LIMIT 子句

    如果 SQL 中没有 LIMIT，追加默认的 LIMIT。
    如果已有 LIMIT 但超过 1000，替换为 1000。

    Args:
        sql: SQL 文本
        default_limit: 默认的最大行数

    Returns:
        处理后的 SQL
    """
    sql_upper = sql.upper()

    # 检查是否已有 LIMIT
    if not re.search(r"\bLIMIT\b", sql_upper):
        return sql.rstrip(";").strip() + f"\nLIMIT {default_limit};"

    # 检查 LIMIT 的值是否超过上限
    limit_match = re.search(r"\bLIMIT\s+(\d+)", sql_upper)
    if limit_match:
        limit_value = int(limit_match.group(1))
        if limit_value > default_limit:
            # 替换为最大值
            sql = re.sub(
                r"\bLIMIT\s+\d+",
                f"LIMIT {default_limit}",
                sql,
                flags=re.IGNORECASE,
            )

    return sql


# ---- 综合校验入口 ----

def validate_sql_safety(sql: str) -> tuple[bool, str, str]:
    """SQL 安全校验入口：依次执行四层校验

    校验顺序：正则黑名单 → AST 类型检查 → 子查询深度 → LIMIT 检查

    Args:
        sql: 待校验的 SQL 文本

    Returns:
        (is_safe, safe_sql, reason)
        - is_safe: 是否通过校验
        - safe_sql: 通过校验后的 SQL（可能追加了 LIMIT）
        - reason: 拒绝原因（通过时为空字符串）
    """
    if not sql or not sql.strip():
        return False, "", "SQL 内容为空"

    sql = sql.strip()

    # 第一层：正则黑名单
    safe, reason = check_blacklist(sql)
    if not safe:
        return False, "", f"安全校验未通过（黑名单校验）: {reason}"

    # 第二层：AST 类型检查
    safe, reason = check_sql_type(sql)
    if not safe:
        return False, "", f"安全校验未通过(sqlparse校验): {reason}"

    # 第三层：子查询深度
    safe, reason = check_subquery_depth(sql, max_depth=settings.SQL_MAX_DEPTH)
    if not safe:
        return False, "", f"安全校验未通过（子查询深度校验）: {reason}"

    # 第四层：追加 LIMIT（这层不是拒绝，是补充）
    safe_sql = ensure_limit(sql, default_limit=1000)

    return True, safe_sql, ""

