import ast

LOOP_NODES = (ast.For, ast.While, ast.AsyncFor)
MAX_LOOP_DEPTH = 2


def _visit_loop(node, depth, issues):
    depth += 1
    if depth > MAX_LOOP_DEPTH:
        issues.append({
            "line": node.lineno,
            "rule": "04_TOO_MANY_LOOPS",
            "message": (
                f"Вложенность циклов превышает {MAX_LOOP_DEPTH} "
                f"(на строке {node.lineno} глубина {depth})"
            ),
        })
    for child in ast.iter_child_nodes(node):
        if isinstance(child, LOOP_NODES):
            _visit_loop(child, depth, issues)
        else:
            _walk_children(child, depth, issues)


def _walk_children(node, depth, issues):
    if isinstance(node, LOOP_NODES):
        _visit_loop(node, depth, issues)
    else:
        for child in ast.iter_child_nodes(node):
            _walk_children(child, depth, issues)


def check_loops(tree):
    issues = []
    _walk_children(tree, 0, issues)
    return issues