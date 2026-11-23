"""Protocol level checks of the simulator itself, so a failing C# test points at the controller, not the stand-in."""
import socket
import time

import pytest


def test_start_needs_prime_and_load_REQ_001(sim):
    assert sim("START", cycles=3)["error"] == "E_STATE"
    sim("PRIME")
    assert sim("START", cycles=3)["error"] == "E_STATE"
    sim("LOAD")
    assert sim("START", cycles=3)["state"] == "RUNNING"


def test_run_completes_REQ_002(sim):
    sim("PRIME"), sim("LOAD"), sim("START", cycles=3)
    time.sleep(0.3)
    st = sim("STATUS")
    assert (st["state"], st["cycle"]) == ("DONE", 3)


def test_abort_REQ_003(sim):
    sim("PRIME"), sim("LOAD"), sim("START", cycles=100)
    assert sim("ABORT")["state"] == "ABORTED"


def test_temperature_fault_REQ_004(sim):
    sim("PRIME"), sim("LOAD"), sim("INJECT", fault="temp_high"), sim("START", cycles=50)
    time.sleep(0.2)
    st = sim("STATUS")
    assert (st["state"], st["error"]) == ("FAULT", "E_TEMP")


def test_stage_fault_REQ_005(sim):
    sim("PRIME"), sim("INJECT", fault="stage_stuck")
    assert sim("LOAD")["error"] == "E_STAGE"
    assert sim("STATUS")["state"] == "PRIMED"


def test_hang_REQ_006(sim):
    sim("INJECT", fault="hang")
    with pytest.raises(socket.timeout):
        sim("STATUS", timeout=0.3)


def test_drop_then_reconnect_REQ_007(sim):
    sim("INJECT", fault="drop")
    assert sim("STATUS") is None
    assert sim("STATUS")["ok"] is True


def test_unknown_command_leaves_state_REQ_008(sim):
    sim("PRIME")
    assert sim("FORMAT_DISK")["error"] == "E_UNKNOWN"
    assert sim("STATUS")["state"] == "PRIMED"
