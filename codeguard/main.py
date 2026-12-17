import json
import sys

from codeguard.analyzer import analyze_file

def main():
    arguments = sys.argv[1:]
    json_output = arguments[:1] == ["--json"]
    if json_output:
        arguments = arguments[1:]

    if len(arguments) != 1:
        if json_output:
            print("Usage: python -m codeguard.main --json <file.py>", file=sys.stderr)
            return 2
        print("Usage: python -m codeguard.main <file.py>")
        return

    file_path = arguments[0]

    try:
        issues = analyze_file(file_path)
    except OSError as e:
        if json_output:
            print(f"Not read file {file_path}: {e}", file=sys.stderr)
            return 1
        print(f"Not read file {file_path}: {e}")
        return

    if json_output:
        print(json.dumps(issues))
        return 0

    if not issues:
        print("No issues found")
        return

    print(f"Found {len(issues)} issues")

    for issue in issues:
        print(
            f"Line {issue['line']}",
            f"Rule {issue['rule']}",
            f"Message {issue['message']}"
        )

if __name__ == "__main__":
    sys.exit(main())
