"""Check local Rojo path mappings without starting a server."""
import argparse
import json
from pathlib import Path, PureWindowsPath
import stat
import sys


def display(value):
    """Keep diagnostics on one line even for untrusted JSON strings."""
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in str(value))


def audit(project):
    # A named pipe can block on open before the byte limit takes effect.
    if not stat.S_ISREG(project.stat().st_mode):
        raise ValueError("expected a regular file for the Rojo project")
    base = project.resolve().parent
    limit = 8 * 1024 * 1024
    with project.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("project JSON exceeds 8 MiB")
    data = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("tree"), dict):
        raise ValueError("expected a project object with a tree object")
    issues = []
    count = 0

    def walk(node, label):
        nonlocal count
        if not isinstance(node, dict):
            issues.append(f"{label}: expected an object")
            return
        if "$path" in node:
            count += 1
            path = node["$path"]
            optional = isinstance(path, dict) and "optional" in path
            if optional:
                path = path["optional"]
            if not isinstance(path, str) or not path.strip() or "\x00" in path:
                issues.append(f"{label}: invalid $path")
            elif (PureWindowsPath(path).anchor or Path(path).anchor
                  or ".." in PureWindowsPath(path).parts):
                # Reject rooted paths and parent traversal before filesystem lookup.
                issues.append(f"{label}: outside project folder or nonlocal path ({path})")
            else:
                target = (base / path).resolve()
                if not target.is_relative_to(base):
                    issues.append(f"{label}: outside project folder ({path})")
                elif not optional and not target.exists():
                    issues.append(f"{label}: missing {path}")
        for key, value in node.items():
            if not key.startswith("$"):
                walk(value, label + "/" + key)

    walk(data["tree"], "tree")
    return count, [display(issue) for issue in issues]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, nargs="?", default=Path("default.project.json"))
    args = parser.parse_args()
    try:
        count, issues = audit(args.project)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Cannot inspect project: {display(exc)}", file=sys.stderr)
        return 2
    print(f"{count} mappings checked, {len(issues)} findings")
    for finding in issues:
        print(f"- {finding}")
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
