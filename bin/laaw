#!/usr/bin/env bash
# LAAW CLI entry point (Linux/macOS).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec env PYTHONPATH="$ROOT/cli" python3 -m laaw "$@"
