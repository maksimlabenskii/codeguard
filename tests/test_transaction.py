import ast
import textwrap

from codeguard.rules.transaction_rule import check_transactions


def parse_code(source):
    return ast.parse(textwrap.dedent(source))


def test_commit_and_rollback_ok():
    tree = parse_code("""
        def transfer(session):
            try:
                session.begin()
                session.commit()
            except Exception:
                session.rollback()
    """)
    assert check_transactions(tree) == []


def test_context_manager_ok():
    tree = parse_code("""
        def transfer(session):
            with session.begin():
                pass
    """)
    assert check_transactions(tree) == []


def test_begin_without_commit():
    tree = parse_code("""
        def transfer(session):
            session.begin()
    """)
    issues = check_transactions(tree)
    assert len(issues) == 1
    assert issues[0]["rule"] == "07_TRANSACTION_NO_COMMIT"


def test_commit_without_rollback():
    tree = parse_code("""
        def transfer(session):
            session.commit()
    """)
    issues = check_transactions(tree)
    assert len(issues) == 1
    assert issues[0]["rule"] == "07_TRANSACTION_NO_ROLLBACK"


def test_commit_without_except_rollback():
    tree = parse_code("""
        def transfer(session):
            try:
                session.commit()
            except Exception:
                pass
    """)
    issues = check_transactions(tree)
    assert any(i["rule"] == "07_TRANSACTION_NO_ROLLBACK" for i in issues)


def test_async_function_checked():
    tree = parse_code("""
        async def transfer(session):
            session.begin()
    """)
    issues = check_transactions(tree)
    assert len(issues) == 1
    assert issues[0]["rule"] == "07_TRANSACTION_NO_COMMIT"