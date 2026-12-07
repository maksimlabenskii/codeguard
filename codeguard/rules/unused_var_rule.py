import ast

class ScopeVisitor(ast.NodeVisitor):
    def __init__(self):
        self.scopes = []
        self.issues = []

    def _current_scope(self):
        return self.scopes[-1] if self.scopes else None

    def _enter_function(self, node):
        args = set()
        for arg in node.args.args + node.args.kwonlyargs + node.args.posonlyargs:
            args.add(arg.arg)
        if node.args.vararg:
            args.add(node.args.vararg.arg)
        if node.args.kwarg:
            args.add(node.args.kwarg.arg)

        self._visit_header(node)
        self._visit_scope(node, args)

    def _visit_header(self, node):
        for field, value in ast.iter_fields(node):
            if field == "body":
                continue
            if isinstance(value, ast.AST):
                self.visit(value)
            elif isinstance(value, list):
                for child in value:
                    self.visit(child)

    def _visit_scope(self, node, args):
        self.scopes.append({
            "node": node,
            "assigned": {},
            "loaded": set(),
            "args": args
        })

        for statement in node.body:
            self.visit(statement)

        scope = self.scopes.pop()
        self._check_scope(scope)

    def _check_scope(self, scope):
        for name, lineno in scope["assigned"].items():
            if name.startswith("_"):
                continue
            if name.startswith("__") and name.endswith("__"):
                continue
            if name in scope["args"]:
                continue
            if name in scope["loaded"]:
                continue

            self.issues.append({
                "line": lineno,
                "rule": "03_UNUSED_VAR",
                "message": f"{name}",
            })

    def visit_Name(self, node):
        scope = self._current_scope()
        if scope is None:
            return

        if isinstance(node.ctx, ast.Store):
            scope["assigned"][node.id] = node.lineno
        elif isinstance(node.ctx, ast.Load):
            if isinstance(scope["node"], ast.ClassDef) and node.id not in scope["assigned"]:
                # Class bodies can read enclosing names, but nested classes
                # cannot resolve unqualified names in the outer class body.
                for enclosing_scope in reversed(self.scopes[:-1]):
                    if not isinstance(enclosing_scope["node"], ast.ClassDef):
                        enclosing_scope["loaded"].add(node.id)
                        break
                return
            scope["loaded"].add(node.id)

    def visit_Assign(self, node):
        self.visit(node.value)
        for target in node.targets:
            self.visit(target)

    def visit_FunctionDef(self, node):
        self._enter_function(node)

    def visit_AsyncFunctionDef(self, node):
        self._enter_function(node)

    def visit_ClassDef(self, node):
        self._visit_header(node)
        self._visit_scope(node, set())

    def visit_Module(self, node):
        self._visit_scope(node, set())

def check_unused_var(tree):
    visitor = ScopeVisitor()
    visitor.visit(tree)
    return visitor.issues



