import os
from pathlib import Path


def normalize_workspace_root(workspace_root):
    return Path(workspace_root).resolve()


def codex_dir(workspace_root):
    return normalize_workspace_root(workspace_root) / ".codex"


def loop_dir(workspace_root):
    return codex_dir(workspace_root) / "ralph-loop"


def state_path(workspace_root):
    return loop_dir(workspace_root) / "state.json"


def workspace_cli_path(workspace_root):
    return loop_dir(workspace_root) / "cli.py"


def workspace_stop_hook_path(workspace_root):
    return loop_dir(workspace_root) / "stop_hook.py"


def hooks_config_path(workspace_root):
    return codex_dir(workspace_root) / "hooks.json"


def codex_home_path():
    override = os.environ.get("RALPH_LOOP_CODEX_HOME")
    if override:
        return Path(override).expanduser().resolve()
    return Path.home() / ".codex"


def codex_config_path():
    return codex_home_path() / "config.toml"


def codex_hooks_path():
    return codex_home_path() / "hooks.json"


def installed_plugin_root():
    return codex_home_path() / "plugins" / "ralph-loop"


def source_runtime_root():
    return Path(__file__).resolve().parents[1]


def source_stop_hook_path():
    return source_runtime_root() / "stop_hook.py"
