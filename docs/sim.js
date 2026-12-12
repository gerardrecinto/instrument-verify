// Browser port of sim/instrument_sim.py. Time is passed in, so tests can drive it.
// scripts/sim_parity.py checks that this and the Python simulator give the same replies.
class Instrument {
  constructor(cycleS) {
    this.cycleS = cycleS; this.state = "IDLE"; this.error = null;
    this.total = 0; this.cycle = 0; this.started = 0; this.faults = new Set();
  }
  tick(now) {
    if (this.state !== "RUNNING") return;
    this.cycle = Math.min(this.total, Math.floor((now - this.started) / this.cycleS));
    if (this.faults.has("temp_high") && this.cycle >= 2) { this.state = "FAULT"; this.error = "E_TEMP"; }
    else if (this.cycle >= this.total) this.state = "DONE";
  }
  status() {
    const hot = this.faults.has("temp_high") && this.cycle >= 2;
    return {ok: true, state: this.state, cycle: this.cycle, total: this.total, temp_c: hot ? 65 : 37, error: this.error};
  }
  // Returns {reply, action}. action is null, "drop" or "hang".
  handle(msg, now) {
    const cmd = msg.cmd;
    if (cmd === "INJECT") { this.faults.add(msg.fault || ""); return {reply: {ok: true}, action: null}; }
    for (const o of ["drop", "hang"]) {
      if (this.faults.has(o + "_link") || this.faults.has(o)) {
        this.faults.delete(o + "_link"); this.faults.delete(o);
        return {reply: null, action: o};
      }
    }
    this.tick(now);
    const ok = r => ({reply: r, action: null});
    if (cmd === "STATUS") return ok(this.status());
    if (cmd === "PRIME" && this.state !== "RUNNING") {
      this.state = "PRIMED"; this.error = null; this.cycle = 0; this.total = 0; return ok(this.status());
    }
    if (cmd === "LOAD" && this.state === "PRIMED") {
      if (this.faults.has("stage_stuck")) { this.faults.delete("stage_stuck"); return ok({ok: false, error: "E_STAGE", state: this.state}); }
      this.state = "LOADED"; return ok(this.status());
    }
    if (cmd === "START" && this.state === "LOADED") {
      const n = msg.cycles;
      if (!Number.isInteger(n) || n < 1 || n > 100) return ok({ok: false, error: "E_ARG", state: this.state});
      this.state = "RUNNING"; this.total = n; this.cycle = 0; this.started = now; return ok(this.status());
    }
    if (cmd === "ABORT" && this.state === "RUNNING") { this.state = "ABORTED"; return ok(this.status()); }
    if (["PRIME", "LOAD", "START", "ABORT"].includes(cmd)) return ok({ok: false, error: "E_STATE", state: this.state});
    return ok({ok: false, error: "E_UNKNOWN", state: this.state});
  }
}
if (typeof module !== "undefined") module.exports = {Instrument};
