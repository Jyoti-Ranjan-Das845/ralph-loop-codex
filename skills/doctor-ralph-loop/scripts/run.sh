#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"
CODEX_HOME_ROOT="${RALPH_LOOP_CODEX_HOME:-${HOME}/.codex}"
INSTALLED_PLUGIN_ROOT="${CODEX_HOME_ROOT}/plugins/ralph-loop"
WORKSPACE_ROOT="${PWD}"

if [[ -f "${INSTALLED_PLUGIN_ROOT}/runtime/cli.py" ]]; then
  RUNTIME_ROOT="${INSTALLED_PLUGIN_ROOT}/runtime"
else
  RUNTIME_ROOT="${PLUGIN_ROOT}/runtime"
fi

exec python3 "${RUNTIME_ROOT}/cli.py" --workspace-root "${WORKSPACE_ROOT}" doctor "$@"
