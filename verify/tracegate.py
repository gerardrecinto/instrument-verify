"""Requirement to test trace gate. Fails if a requirement has no test or a test cites an unknown requirement.

Usage: python3 verify/tracegate.py requirements.csv tests dotnet/RunController.Tests [--out TRACE.md]
"""
import csv
import re
import sys
from pathlib import Path

REQ = re.compile(r"REQ[-_](\d{3})")
EXTS = {".py", ".cs"}


def load_requirements(path):
    with open(path, newline="") as f:
        return {row["id"]: row["text"] for row in csv.DictReader(f)}


def scan(roots):
    found = {}
    for root in roots:
        for p in sorted(Path(root).rglob("*")):
            if p.suffix in EXTS and p.name != "test_trace.py" and "obj" not in p.parts and "bin" not in p.parts:
                for i, line in enumerate(p.read_text().splitlines(), 1):
                    for num in REQ.findall(line):
                        found.setdefault(f"REQ-{num}", []).append(f"{p}:{i}")
    return found


def check(reqs, found):
    problems = [f"{r} has no test" for r in reqs if r not in found]
    problems += [f"{r} cited at {found[r][0]} but not in requirements" for r in found if r not in reqs]
    return problems


def matrix(reqs, found):
    rows = ["| Requirement | Text | Tests |", "|---|---|---|"]
    for r, text in reqs.items():
        rows.append(f"| {r} | {text} | {len(found.get(r, []))} |")
    return "\n".join(rows) + "\n"


def main(argv):
    out = None
    if "--out" in argv:
        i = argv.index("--out")
        out = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    reqs = load_requirements(argv[0])
    found = scan(argv[1:])
    if out:
        Path(out).write_text(matrix(reqs, found))
    problems = check(reqs, found)
    for p in problems:
        print("FAIL", p)
    print(f"{len(reqs) - sum(r not in found for r in reqs)}/{len(reqs)} requirements traced")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
