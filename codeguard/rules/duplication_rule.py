import ast

MIN_BLOCK_LENGTH = 2

def _normalize(node):
    if isinstance(node, ast.Name):
        return ("Name", node.ctx.__class__.__name__)
    if isinstance(node, ast.Constant):
        return ("Constant", type(node.value).__name__)
    if isinstance(node, ast.arg):
        return ("arg",)
    if isinstance(node, ast.Attribute):
        return ("Attribute", _normalize(node.value))
    if isinstance(node, ast.Call):
        return (
            "Call",
            _normalize(node.func),
            tuple(_normalize(a) for a in node.args),
            tuple(_normalize(k) for k in node.keywords),
        )
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return (
            node.__class__.__name__,
            tuple(_normalize(s) for s in node.body),
        )
    if isinstance(node, ast.stmt):
        fields = []
        for field in node._fields:
            value = getattr(node, field, None)
            if isinstance(value, ast.AST):
                fields.append(_normalize(value))
            elif isinstance(value, list):
                fields.append(tuple(
                    _normalize(v) if isinstance(v, ast.AST) else v
                    for v in value
                ))
            else:
                fields.append(value)
        return (node.__class__.__name__, tuple(fields))
    return (node.__class__.__name__,)


def _body_signature(body):
    return tuple(_normalize(stmt) for stmt in body)


def _is_trivial(body):
    return len(body) < MIN_BLOCK_LENGTH


def _collect_functions(tree):
    result = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not _is_trivial(node.body):
                result.append(node)
    return result


def check_duplication(tree):
    issues = []
    functions = _collect_functions(tree)
    seen = {}

    for func in functions:
        signature = _body_signature(func.body)
        if signature in seen:
            first = seen[signature]
            issues.append({
                "line": func.lineno,
                "rule": "08_DUPLICATED_CODE",
                "message": (
                    f"Тело функции '{func.name}' дублирует тело функции "
                    f"'{first.name}' (строка {first.lineno})"
                ),
            })
        else:
            seen[signature] = func

    return issues