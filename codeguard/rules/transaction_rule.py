import ast

TRANSACTION_METHODS = {"commit", "rollback", "begin", "transaction"}


def _call_attr_name(node):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        return node.func.attr
    return None


def _contains_call(body, names):
    for statement in body:
        for child in ast.walk(statement):
            attr = _call_attr_name(child)
            if attr in names:
                return True
    return False


def _has_rollback_in_except(node):
    for child in ast.walk(node):
        if isinstance(child, ast.ExceptHandler):
            if _contains_call(child.body, {"rollback"}):
                return True
    return False


def _has_transaction_context_manager(node):
    for child in ast.walk(node):
        if isinstance(child, ast.With):
            for item in child.items:
                call = item.context_expr
                if _call_attr_name(call) in {"begin", "transaction"}:
                    return True
    return False


def _check_function(node, issues):
    body = node.body

    has_commit = _contains_call(body, {"commit"})
    has_begin = _contains_call(body, {"begin", "transaction"})
    has_rollback = _contains_call(body, {"rollback"})
    has_context = _has_transaction_context_manager(node)

    if has_context:
        return

    if has_begin and not has_commit:
        issues.append({
            "line": node.lineno,
            "rule": "07_TRANSACTION_NO_COMMIT",
            "message": (
                f"Функция '{node.name}' открывает транзакцию "
                f"(begin/transaction), но не вызывает commit"
            ),
        })

    if has_commit and not has_rollback and not _has_rollback_in_except(node):
        issues.append({
            "line": node.lineno,
            "rule": "07_TRANSACTION_NO_ROLLBACK",
            "message": (
                f"Функция '{node.name}' вызывает commit, но не содержит "
                f"rollback в обработке исключений"
            ),
        })


def check_transactions(tree):
    issues = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            _check_function(node, issues)

    return issues