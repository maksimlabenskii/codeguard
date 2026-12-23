import ast
import textwrap

from codeguard.rules.duplication_rule import check_duplication


def parse_code(source):
    return ast.parse(textwrap.dedent(source))


def test_no_duplication_ok():
    tree = parse_code("""
        def first(a):
            x = a + 1
            return x

        def second(b):
            y = b * 2
            print(y)
    """)
    assert check_duplication(tree) == []


def test_duplicated_functions():
    tree = parse_code("""
        def first(a):
            x = a + 1
            return x

        def second(b):
            y = b + 1
            return y
    """)
    issues = check_duplication(tree)
    assert len(issues) == 1
    assert issues[0]["rule"] == "08_DUPLICATED_CODE"
    assert "second" in issues[0]["message"]
    assert "first" in issues[0]["message"]


def test_short_functions_ignored():
    tree = parse_code("""
        def first():
            pass

        def second():
            pass
    """)
    assert check_duplication(tree) == []


def test_three_duplicates_reported_twice():
    tree = parse_code("""
        def first(a):
            x = a + 1
            return x

        def second(b):
            y = b + 1
            return y

        def third(c):
            z = c + 1
            return z
    """)
    issues = check_duplication(tree)
    assert len(issues) == 2
    assert all(i["rule"] == "08_DUPLICATED_CODE" for i in issues)


def test_different_constants_ignored():
    tree = parse_code("""
        def first(a):
            x = a + 1
            return x

        def second(b):
            y = b + 100
            return y
    """)
    issues = check_duplication(tree)
    assert len(issues) == 1