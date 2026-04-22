import json
import shutil
import tempfile
from pathlib import Path

from .paths import (
    hooks_config_path,
    loop_dir,
    normalize_workspace_root,
    source_runtime_root,
    source_stop_hook_path,
    workspace_stop_hook_path,
)


def stop_hook_command(workspace_root, python_command="python3"):
    if workspace_root is None:
        hook_path = source_stop_hook_path()
    else:
        hook_path = workspace_stop_hook_path(workspace_root)
    return f'{python_command} "{hook_path}"'


def merge_stop_hook_config(existing_config, command):
    if existing_config is None:
        config = {}
    elif not isinstance(existing_config, dict):
        raise ValueError("hooks config must be a dict")
    else:
        config = json.loads(json.dumps(existing_config))

    hooks = config.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError("hooks field must be an object")

    stop_groups = hooks.setdefault("Stop", [])
    if not isinstance(stop_groups, list):
        raise ValueError("Stop hooks must be a list")

    for group in stop_groups:
        if not isinstance(group, dict):
            continue
        entries = group.get("hooks")
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if (
                isinstance(entry, dict)
                and entry.get("type") == "command"
                and entry.get("command") == command
            ):
                return config

    stop_groups.append(
        {
            "hooks": [
                {
                    "type": "command",
                    "command": command,
                }
            ]
        }
    )
    return config


def install_workspace(workspace_root, python_command="python3"):
    workspace_root = normalize_workspace_root(workspace_root)
    loop_home = loop_dir(workspace_root)
    loop_home.mkdir(parents=True, exist_ok=True)
    hooks_path = hooks_config_path(workspace_root)
    source_root = source_runtime_root()

    if source_root != loop_home:
        for source in sorted(source_root.iterdir()):
            if source.name == "__pycache__":
                continue
            destination = loop_home / source.name
            if source.is_dir():
                shutil.copytree(source, destination, dirs_exist_ok=True, copy_function=shutil.copy)
            else:
                shutil.copy(source, destination)

    if hooks_path.exists():
        existing = json.loads(hooks_path.read_text(encoding="utf-8"))
    else:
        existing = {}

    merged = merge_stop_hook_config(existing, stop_hook_command(workspace_root, python_command))
    hooks_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=str(hooks_path.parent),
        delete=False,
    ) as handle:
        json.dump(merged, handle, indent=2, sort_keys=True)
        handle.write("\n")
        temp_path = Path(handle.name)
    temp_path.replace(hooks_path)

    return {
        "cli_path": str(loop_home / "cli.py"),
        "hook_path": str(loop_home / "stop_hook.py"),
        "hooks_path": str(hooks_path),
    }
