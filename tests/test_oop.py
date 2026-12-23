import ast
import textwrap

from codeguard.rules.oop_rule import check_oop


def parse_code(source):
    return ast.parse(textwrap.dedent(source))


def test_class_with_methods_ok():
    tree = parse_code("""
        class Service:
            def __init__(self):
                self.value = 1

            def run(self):
                return self.value

            def stop(self):
                self.value = 0
    """)
    assert check_oop(tree) == []


def test_class_without_methods():
    tree = parse_code("""
        class Data:
            value = 10
    """)
    issues = check_oop(tree)
    assert len(issues) == 1
    assert issues[0]["rule"] == "09_CLASS_NO_METHODS"
    assert "Data" in issues[0]["message"]


def test_class_single_method():
    tree = parse_code("""
        class Formatter:
            def __init__(self):
                pass

            def format(self, value):
                return str(value)
    """)
    issues = check_oop(tree)
    assert len(issues) == 1
    assert issues[0]["rule"] == "09_CLASS_SINGLE_METHOD"
    assert "format" in issues[0]["message"]


def test_duplicated_classes():
    tree = parse_code("""
        class First:
            def run(self):
                return 1

            def stop(self):
                return 0

        class Second:
            def run(self):
                return 2

            def stop(self):
                return 3
    """)
    issues = check_oop(tree)
    assert len(issues) == 1
    assert issues[0]["rule"] == "09_DUPLICATED_CLASSES"
    assert "Second" in issues[0]["message"]
    assert "First" in issues[0]["message"]


def test_async_method_counts():
    tree = parse_code("""
        class Worker:
            async def run(self):
                return 1
    """)
    issues = check_oop(tree)
    assert len(issues) == 1
    assert issues[0]["rule"] == "09_CLASS_SINGLE_METHOD"