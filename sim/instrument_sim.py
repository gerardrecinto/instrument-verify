"""Stand-in for an instrument's control interface. JSON lines over TCP, one command per connection.

Run: python3 sim/instrument_sim.py --port 0   (prints "PORT <n>" once it is listening)
"""
import argparse
import json
import socketserver
import threading
import time

STATES = ("IDLE", "PRIMED", "LOADED", "RUNNING", "DONE", "ABORTED", "FAULT")


class Instrument:
    def __init__(self, cycle_s):
        self.cycle_s = cycle_s
        self.lock = threading.Lock()
        self.state = "IDLE"
        self.error = None
        self.total = 0
        self.cycle = 0
        self.started = 0.0
        self.faults = set()

    def _tick(self):
        if self.state != "RUNNING":
            return
        self.cycle = min(self.total, int((time.monotonic() - self.started) / self.cycle_s))
        if "temp_high" in self.faults and self.cycle >= 2:
            self.state, self.error = "FAULT", "E_TEMP"
        elif self.cycle >= self.total:
            self.state = "DONE"

    def _status(self):
        temp = 65.0 if "temp_high" in self.faults and self.cycle >= 2 else 37.0
        return {"ok": True, "state": self.state, "cycle": self.cycle, "total": self.total,
                "temp_c": temp, "error": self.error}

    def handle(self, msg):
        """Returns (reply, action). action is None, "drop" or "hang" (one-shot faults)."""
        with self.lock:
            cmd = msg.get("cmd")
            if cmd == "INJECT":
                self.faults.add(msg.get("fault", ""))
                return {"ok": True}, None
            for one_shot in ("drop", "hang"):
                if one_shot + "_link" in self.faults or one_shot in self.faults:
                    self.faults -= {one_shot + "_link", one_shot}
                    return None, one_shot
            self._tick()
            if cmd == "STATUS":
                return self._status(), None
            if cmd == "PRIME" and self.state != "RUNNING":
                self.state, self.error, self.cycle, self.total = "PRIMED", None, 0, 0
                return self._status(), None
            if cmd == "LOAD" and self.state == "PRIMED":
                if "stage_stuck" in self.faults:
                    self.faults.discard("stage_stuck")
                    return {"ok": False, "error": "E_STAGE", "state": self.state}, None
                self.state = "LOADED"
                return self._status(), None
            if cmd == "START" and self.state == "LOADED":
                n = msg.get("cycles")
                if not isinstance(n, int) or not 1 <= n <= 100:
                    return {"ok": False, "error": "E_ARG", "state": self.state}, None
                self.state, self.total, self.cycle, self.started = "RUNNING", n, 0, time.monotonic()
                return self._status(), None
            if cmd == "ABORT" and self.state == "RUNNING":
                self.state = "ABORTED"
                return self._status(), None
            if cmd in ("PRIME", "LOAD", "START", "ABORT"):
                return {"ok": False, "error": "E_STATE", "state": self.state}, None
            return {"ok": False, "error": "E_UNKNOWN", "state": self.state}, None


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        line = self.rfile.readline()
        try:
            msg = json.loads(line)
        except ValueError:
            msg = {}
        reply, action = self.server.instrument.handle(msg if isinstance(msg, dict) else {})
        if action == "drop":
            return
        if action == "hang":
            time.sleep(self.server.hang_s)
            return
        self.wfile.write((json.dumps(reply) + "\n").encode())


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--cycle-ms", type=int, default=50)
    p.add_argument("--hang-s", type=float, default=5.0)
    a = p.parse_args()
    srv = Server(("127.0.0.1", a.port), Handler)
    srv.instrument = Instrument(a.cycle_ms / 1000)
    srv.hang_s = a.hang_s
    print(f"PORT {srv.server_address[1]}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
