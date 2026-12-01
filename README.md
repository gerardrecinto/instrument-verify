# instrument-verify-lab

**Live site:** [https://gerardrecinto.github.io/instrument-verify/](https://gerardrecinto.github.io/instrument-verify/)

How to verify control software for a lab instrument when you cannot put the hardware in CI: a hardware stand-in with fault injection, a C# run controller tested with MSTest against it, and a gate that fails the build if a requirement has no test.

It runs on a simulator. It is not an instrument driver, and it makes no claim about any regulated process.

## Run it

Needs Python 3.10+, the .NET 6 SDK and pytest. About 2 minutes.

```bash
git clone https://github.com/gerardrecinto/instrument-verify-lab.git && cd instrument-verify-lab
python3 -m pip install pytest
./scripts/verify.sh
```

You should see `11 passed`, `8/8 requirements traced` and `Passed! - Failed: 0, Passed: 8`. The trace matrix is written to `TRACE.md`.

If the C# tests fail with "could not start python3", set `INSTRUMENT_SIM_PYTHON` to your Python path.

## What is in it

| Part | What it does |
|---|---|
| `sim/instrument_sim.py` | Stand-in for the instrument: prime, load, run N cycles, abort. JSON lines over TCP. Faults you can inject: `temp_high`, `stage_stuck`, `hang`, `drop`. |
| `dotnet/RunController` | C# client. One command per connection, a timeout on every call, typed errors (`E_STATE`, `E_STAGE`, `E_TEMP`, `E_TIMEOUT`, `ConnectionLostException`). Built with analyzers and warnings as errors. |
| `dotnet/RunController.Tests` | 8 MSTest integration tests. Each starts its own simulator on a free port, so no test depends on another. |
| `tests/` | 11 pytest tests. Eight check the simulator itself, so a red C# test points at the controller and not the stand-in. Three test the trace gate. |
| `requirements.csv` and `verify/tracegate.py` | 8 requirements. The gate fails if one has no test, or a test cites one that does not exist, and writes `TRACE.md`. |
| `scripts/verify.sh` and `.github/workflows/ci.yml` | The same three steps locally and in GitHub Actions. |

## Choices

- **Simulator first, hardware later.** It runs on every commit and can force faults that are rare or unsafe on real hardware. It costs fidelity: timing and electrical behavior are not modeled, so it does not replace a run on the real instrument. Add a hardware lane when the simulator stops finding bugs.
- **One command per connection.** A dropped link cannot leave a half-open socket, and reconnect is the normal path. It costs a connect per call; a streaming status feed would need a persistent connection.
- **Trace by test name or category.** A requirement ID in a test is enough for a gate and needs no extra tool. It proves a test exists, not that it asserts the right thing, so a reviewer still reads the tests.

## Not covered

No real hardware, no firmware, no security testing, and no Windows run in CI.
