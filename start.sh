#!/usr/bin/env bash
# Start Narrowcast on 0.0.0.0, honouring $PORT (default 8000 for uvicorn).
set -euo pipefail
cd "$(dirname "$0")"
exec python3 -m uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}"
