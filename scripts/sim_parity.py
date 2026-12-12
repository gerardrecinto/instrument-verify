"""The browser simulator (docs/sim.js) must answer exactly like sim/instrument_sim.py.

Runs the same timed command script through both and compares every reply.
Run: python3 scripts/sim_parity.py   (needs node)
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sim"))
import instrument_sim as s  # noqa: E402

# (time, message). "none" replies mean drop or hang.
SCRIPT = [
    (0, {"cmd": "STATUS"}), (0, {"cmd": "LOAD"}), (0, {"cmd": "START", "cycles": 3}),
    (0, {"cmd": "PRIME"}), (0, {"cmd": "LOAD"}), (0, {"cmd": "START", "cycles": 0}),
    (0, {"cmd": "START", "cycles": 101}), (0, {"cmd": "START", "cycles": "x"}),
    (1, {"cmd": "START", "cycles": 4}), (1.3, {"cmd": "STATUS"}), (2.2, {"cmd": "STATUS"}),
    (9, {"cmd": "STATUS"}), (9, {"cmd": "ABORT"}), (9, {"cmd": "NOPE"}),
    (10, {"cmd": "PRIME"}), (10, {"cmd": "INJECT", "fault": "stage_stuck"}), (10, {"cmd": "LOAD"}),
    (10, {"cmd": "LOAD"}), (11, {"cmd": "START", "cycles": 10}), (11.1, {"cmd": "ABORT"}),
    (11.2, {"cmd": "STATUS"}), (12, {"cmd": "PRIME"}), (12, {"cmd": "LOAD"}),
    (12, {"cmd": "INJECT", "fault": "temp_high"}), (12, {"cmd": "START", "cycles": 10}),
    (12.4, {"cmd": "STATUS"}), (13, {"cmd": "STATUS"}), (13, {"cmd": "PRIME"}),
    (14, {"cmd": "INJECT", "fault": "drop"}), (14, {"cmd": "STATUS"}), (14, {"cmd": "STATUS"}),
    (15, {"cmd": "INJECT", "fault": "hang"}), (15, {"cmd": "STATUS"}), (15, {"cmd": "STATUS"}),
]


def python_replies():
    now = [0.0]
    s.time.monotonic = lambda: now[0]
    inst = s.Instrument(0.5)
    out = []
    for t, msg in SCRIPT:
        now[0] = t
        reply, action = inst.handle(msg)
        out.append(action if reply is None else reply)
    return out


def js_replies():
    code = """
const {Instrument} = require("./docs/sim.js");
const script = %s;
const inst = new Instrument(0.5);
console.log(JSON.stringify(script.map(([t, m]) => { const r = inst.handle(m, t); return r.reply === null ? r.action : r.reply; })));
""" % json.dumps(SCRIPT)
    return json.loads(subprocess.run(["node", "-e", code], cwd=ROOT, capture_output=True, text=True, check=True).stdout)


if __name__ == "__main__":
    a, b = python_replies(), js_replies()
    bad = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    assert len(a) == len(b) and not bad, f"mismatch at {bad}: {[(SCRIPT[i], a[i], b[i]) for i in bad]}"
    print(f"sim parity ok: {len(a)} commands")
