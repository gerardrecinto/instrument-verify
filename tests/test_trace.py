import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "verify"))
import tracegate as gate  # noqa: E402


def test_untested_requirement_fails():
    reqs = {"REQ-001": "a", "REQ-002": "b"}
    assert gate.check(reqs, {"REQ-001": ["t.py:1"]}) == ["REQ-002 has no test"]


def test_unknown_citation_fails():
    problems = gate.check({"REQ-001": "a"}, {"REQ-001": ["t.py:1"], "REQ-009": ["t.py:5"]})
    assert problems == ["REQ-009 cited at t.py:5 but not in requirements"]


def test_all_traced_passes(tmp_path):
    (tmp_path / "t.py").write_text("def test_x_REQ_001(): pass  # REQ-001\n")
    assert gate.check({"REQ-001": "a"}, gate.scan([tmp_path])) == []
