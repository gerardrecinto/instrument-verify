import json
import socket
import subprocess
import sys
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parent.parent / "sim" / "instrument_sim.py"


@pytest.fixture
def sim():
    proc = subprocess.Popen([sys.executable, str(SIM), "--port", "0", "--cycle-ms", "20", "--hang-s", "2"],
                            stdout=subprocess.PIPE, text=True)
    port = int(proc.stdout.readline().split()[1])

    def send(cmd, timeout=1.0, **kw):
        with socket.create_connection(("127.0.0.1", port), timeout=timeout) as s:
            s.sendall((json.dumps({"cmd": cmd, **kw}) + "\n").encode())
            data = s.makefile().readline()
        return json.loads(data) if data else None

    yield send
    proc.kill()
    proc.wait()
