from typing import Optional
from datetime import datetime, date

# 图表类型常量
CHART_BAR = "bar"           # 柱状图
CHART_LINE = "line"         # 折线图
CHART_PIE = "pie"           # 饼图
CHART_TABLE = "table"       # 纯表格（不生成图表）


def _looks_like_date(values: list) -> bool:
    """判断值是否像日期"""
    date_formats = ["%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d", "%Y年%m月%d日"]
    for val in values:
        str_val = str(val)
        is_date = False
        for fmt in date_formats:
            try:
                datetime.strptime(str_val, fmt)
                is_date = True
                break
            except ValueError:
                continue
        if not is_date:
            return False
    return True



def _analyze_column_types(columns: list[str], rows: list[dict]) -> dict:
    """
    分析每列的数据类型

    返回: {"col_name": "numeric" / "text" / "date", ...}
    """
    column_types = {}

    for col in columns:
        # 取前 5 行的值来判断类型
        sample_values = [row.get(col) for row in rows[:5] if row.get(col) is not None]

        if not sample_values:
            column_types[col] = "text"
            continue

        # 判断是否为数值类型
        numeric_count = 0
        for val in sample_values:
            try:
                float(val)
                numeric_count += 1
            except (ValueError, TypeError):
                pass

        if numeric_count == len(sample_values):
            column_types[col] = "numeric"
            continue

        # 判断是否为日期类型
        if _looks_like_date(sample_values):
            column_types[col] = "date"
            continue

        # 默认为文本
        column_types[col] = "text"

    return column_types



def detect_chart_type(columns: list[str], rows: list[dict]) -> str:
    """
    根据查询结果的列特征自动判断最适合的图表类型

    参数:
        columns: 列名列表，如 ["region", "total_sales"]
        rows: 数据行列表，如 [{"region": "华东", "total_sales": 15000}, ...]

    返回: 图表类型字符串 ("bar" / "line" / "pie" / "table")
    """
    if not columns or not rows:
        return CHART_TABLE

    # 如果列数只有 1 列（比如 SELECT COUNT(*)），用表格展示
    if len(columns) == 1:
        return CHART_TABLE

    # 如果列数 > 10，太复杂，用表格
    if len(columns) > 10:
        return CHART_TABLE

    # 分析每列的数据类型
    column_types = _analyze_column_types(columns, rows)

    # 找出分类列（文本/日期）和数值列
    category_cols = [col for col, ctype in column_types.items() if ctype in ("text", "date")]
    numeric_cols = [col for col, ctype in column_types.items() if ctype == "numeric"]

    # 没有数值列 → 表格（比如 SELECT name, email FROM users）
    if not numeric_cols:
        return CHART_TABLE

    # 没有分类列 → 表格（全是数值没有分类维度）
    if not category_cols:
        return CHART_TABLE

    # 取第一个分类列作为 X 轴
    first_category = category_cols[0]

    # 规则判断
    if column_types[first_category] == "date":
        # 分类列是日期 → 折线图（展示趋势）
        return CHART_LINE

    category_values = [row[first_category] for row in rows if row.get(first_category)]
    unique_count = len(set(category_values))

    if len(numeric_cols) == 1 and unique_count <= 8:
        # 1 个数值列 + 分类值不超过 8 个 → 饼图（占比分布）
        return CHART_PIE

    if len(numeric_cols) >= 1:
        # 有数值列 + 有分类列 → 柱状图
        return CHART_BAR

    return CHART_TABLE



def _generate_bar_config(rows: list[dict], category_col: str, numeric_cols: list[str]) -> dict:
    """生成柱状图配置"""
    categories = [str(row.get(category_col, "")) for row in rows]

    series = []
    for col in numeric_cols:
        data = [float(row.get(col, 0) or 0) for row in rows]
        series.append({
            "name": col,
            "type": "bar",
            "data": data,
        })

    return {
        "tooltip": {"trigger": "axis"},
        "legend": {"data": numeric_cols},
        "xAxis": {
            "type": "category",
            "data": categories,
            "axisLabel": {"rotate": categories.__len__() > 8 and 45 or 0},
        },
        "yAxis": {"type": "value"},
        "series": series,
    }


def _generate_line_config(rows: list[dict], category_col: str, numeric_cols: list[str]) -> dict:
    """生成折线图配置"""
    categories = [str(row.get(category_col, "")) for row in rows]

    series = []
    for col in numeric_cols:
        data = [float(row.get(col, 0) or 0) for row in rows]
        series.append({
            "name": col,
            "type": "line",
            "data": data,
            "smooth": True,
        })

    return {
        "tooltip": {"trigger": "axis"},
        "legend": {"data": numeric_cols},
        "xAxis": {
            "type": "category",
            "data": categories,
            "boundaryGap": False,
        },
        "yAxis": {"type": "value"},
        "series": series,
    }


def _generate_pie_config(rows: list[dict], category_col: str, value_col: str) -> dict:
    """生成饼图配置"""
    data = []
    for row in rows:
        name = str(row.get(category_col, ""))
        value = float(row.get(value_col, 0) or 0)
        data.append({"name": name, "value": value})

    return {
        "tooltip": {"trigger": "item", "formatter": "{b}: {c} ({d}%)"},
        "legend": {
            "orient": "vertical",
            "left": "left",
        },
        "series": [{
            "type": "pie",
            "radius": "60%",
            "data": data,
            "emphasis": {
                "itemStyle": {
                    "shadowBlur": 10,
                    "shadowOffsetX": 0,
                    "shadowColor": "rgba(0, 0, 0, 0.5)",
                }
            },
        }],
    }



def generate_echarts_config(
    columns: list[str], rows: list[dict], chart_type: str
) -> dict:
    """
    根据查询结果和图表类型生成 ECharts option 配置

    参数:
        columns: 列名列表
        rows: 数据行列表
        chart_type: 图表类型 ("bar" / "line" / "pie")

    返回: ECharts option 字典，前端直接用 echarts.setOption(config) 渲染
    """
    if chart_type == CHART_TABLE:
        return {}  # 表格不需要 ECharts 配置

    # 分析列类型
    column_types = _analyze_column_types(columns, rows)
    category_cols = [col for col, ctype in column_types.items() if ctype in ("text", "date")]
    numeric_cols = [col for col, ctype in column_types.items() if ctype == "numeric"]

    if not category_cols or not numeric_cols:
        return {}

    first_category = category_cols[0]

    if chart_type == CHART_PIE:
        return _generate_pie_config(rows, first_category, numeric_cols[0])
    elif chart_type == CHART_LINE:
        return _generate_line_config(rows, first_category, numeric_cols)
    elif chart_type == CHART_BAR:
        return _generate_bar_config(rows, first_category, numeric_cols)

    return {}

