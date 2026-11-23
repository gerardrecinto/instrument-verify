#!/usr/bin/env bash
# One command for the whole check: simulator tests, trace gate, C# integration tests.
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m pytest -q
python3 verify/tracegate.py requirements.csv tests dotnet/RunController.Tests --out TRACE.md
dotnet test dotnet/RunController.Tests -v q
