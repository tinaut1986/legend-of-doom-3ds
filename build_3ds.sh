#!/usr/bin/env bash
# Build the CIA and optionally send it to the console over FTP.
# Interactive menu with no arguments; see `./build_3ds.sh --help`.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# devkitPro's MSYS2 shell has no Python of its own: find the Windows one (tools/windows-host.sh).
# shellcheck source=platform/3ds/tools/windows-host.sh
source "$ROOT_DIR/platform/3ds/tools/windows-host.sh"
if lod3ds_is_windows; then
    lod3ds_windows_python "${LOD3DS_BUILD_ROOT:-$ROOT_DIR/build-3ds}/host-bin" || true
    export PYTHONUTF8=1
fi

if command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_BIN="python"
else
    echo "Error: Python 3 not found." >&2
    exit 1
fi

exec "$PYTHON_BIN" "$ROOT_DIR/platform/3ds/tools/build_3ds.py" "$@"
