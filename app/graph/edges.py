


def route_by_intent(state: dict) -> str:
    """
    根据意图识别结果决定走哪条路径
    query_data：查询数据  chat：聊天
    """
    intent = state.get("intent", "chat")
    return intent


def route_by_safety(state: dict) -> str:
    """根据 SQL 安全校验结果决定走哪条路径"""
    if state.get("sql_is_safe"):
        # 校验通过
        return "safe"
    else:
        # 校验失败
        return "unsafe"


def route_by_confirmed(state: dict) -> str:
    """用户是否确认执行sql"""
    if state.get("user_confirmed") and state.get("sql_is_safe"):
        # 确认执行
        return "confirmed"
    else:
        # 取消执行
        return "unconfirmed"

