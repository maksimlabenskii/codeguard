import ast


def _methods_of(node):
    return [
        child for child in node.body
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]


def _method_names(node):
    return sorted(m.name for m in _methods_of(node))


def check_oop(tree):
    issues = []
    classes = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef)
    ]

    seen = {}

    for cls in classes:
        methods = _methods_of(cls)
        method_names = [m.name for m in methods]
        non_init = [n for n in method_names if n != "__init__"]

        if len(methods) == 0:
            issues.append({
                "line": cls.lineno,
                "rule": "09_CLASS_NO_METHODS",
                "message": (
                    f"Класс '{cls.name}' не содержит методов: "
                    f"для хранения данных достаточно структуры или dataclass"
                ),
            })
        elif len(non_init) == 1:
            issues.append({
                "line": cls.lineno,
                "rule": "09_CLASS_SINGLE_METHOD",
                "message": (
                    f"Класс '{cls.name}' содержит один метод '{non_init[0]}': "
                    f"возможно, его логичнее вынести в отдельную функцию"
                ),
            })

        signature = tuple(sorted(method_names))
        if signature and signature in seen:
            first = seen[signature]
            issues.append({
                "line": cls.lineno,
                "rule": "09_DUPLICATED_CLASSES",
                "message": (
                    f"Класс '{cls.name}' имеет тот же набор методов, что и "
                    f"'{first.name}' (строка {first.lineno})"
                ),
            })
        elif signature:
            seen[signature] = cls

    return issues