import json
import subprocess
import sys


def test_json_output_contains_diagnostics(tmp_path):
    source = tmp_path / "example with spaces.py"
    source.write_text("def BadName():\n    pass\n", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "-B", "-m", "codeguard.main", "--json", str(source)],
        capture_output=True,
        text=True,
        check=True,
    )

    issues = json.loads(result.stdout)
    assert len(issues) == 1
    assert issues[0]["line"] == 1
    assert issues[0]["rule"] == "06_FUNC_NAMING"
    assert "BadName" in issues[0]["message"]


def test_json_mode_reports_missing_file_on_stderr(tmp_path):
    result = subprocess.run(
        [sys.executable, "-B", "-m", "codeguard.main", "--json", str(tmp_path / "missing.py")],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert result.stdout == ""
    assert "missing.py" in result.stderr
