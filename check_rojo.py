"""Check local Rojo path mappings without starting a server."""
import argparse
import json
from pathlib import Path
import sys


def audit(project):
    base = project.resolve().parent
    data = json.loads(project.read_text(encoding="utf-8-sig"))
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
    return count, issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, nargs="?", default=Path("default.project.json"))
    args = parser.parse_args()
    try:
        count, issues = audit(args.project)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Cannot inspect project: {exc}", file=sys.stderr)
        return 2
    print(f"{count} mappings checked, {len(issues)} findings")
    for finding in issues:
        print(f"- {finding}")
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
