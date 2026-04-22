#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path


PLUGIN_NAME = "ralph-loop"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Uninstall the Ralph Loop plugin from the current user's Codex plugin directories.",
    )
    parser.add_argument(
        "--home",
        help="Override the target home directory for testing.",
    )
    return parser.parse_args()


def home_root_from_args(args: argparse.Namespace) -> Path:
    if args.home:
        return Path(args.home).expanduser().resolve()
    return Path.home().resolve()


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=str(path.parent),
        delete=False,
    ) as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
        temp_path = Path(handle.name)
    temp_path.replace(path)


def hook_command_for(home_root: Path) -> str:
    stop_hook = (home_root / ".codex" / "plugins" / PLUGIN_NAME / "runtime" / "stop_hook.py").resolve()
    return f'python3 "{stop_hook}"'


def remove_hook_entry(home_root: Path) -> bool:
    hooks_path = home_root / ".codex" / "hooks.json"
    if not hooks_path.exists():
        return False

    payload = json.loads(hooks_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        return False

    hooks = payload.get("hooks")
    if not isinstance(hooks, dict):
        return False

    stop_groups = hooks.get("Stop")
    if not isinstance(stop_groups, list):
        return False

    command = hook_command_for(home_root)
    removed = False
    filtered_groups = []
    for group in stop_groups:
        if not isinstance(group, dict):
            filtered_groups.append(group)
            continue

        entries = group.get("hooks")
        if not isinstance(entries, list):
            filtered_groups.append(group)
            continue

        new_entries = [
            entry
            for entry in entries
            if not (
                isinstance(entry, dict)
                and entry.get("type") == "command"
                and entry.get("command") == command
            )
        ]
        if len(new_entries) != len(entries):
            removed = True

        if new_entries:
            kept = dict(group)
            kept["hooks"] = new_entries
            filtered_groups.append(kept)

    hooks["Stop"] = filtered_groups
    write_json(hooks_path, payload)
    return removed


def uninstall_home_plugin(home_root: Path) -> dict[str, object]:
    plugin_root = home_root / ".codex" / "plugins" / PLUGIN_NAME
    marketplace_path = home_root / ".agents" / "plugins" / "marketplace.json"
    hooks_path = home_root / ".codex" / "hooks.json"

    removed_plugin_root = False
    if plugin_root.exists():
        shutil.rmtree(plugin_root)
        removed_plugin_root = True

    removed_marketplace_entry = False
    if marketplace_path.exists():
        marketplace = json.loads(marketplace_path.read_text(encoding="utf-8"))
        plugins = marketplace.get("plugins", [])
        if isinstance(plugins, list):
            filtered = [
                entry
                for entry in plugins
                if not (isinstance(entry, dict) and entry.get("name") == PLUGIN_NAME)
            ]
            removed_marketplace_entry = len(filtered) != len(plugins)
            marketplace["plugins"] = filtered
            write_json(marketplace_path, marketplace)

    removed_hook_entry = remove_hook_entry(home_root)

    return {
        "removed_plugin_root": removed_plugin_root,
        "removed_marketplace_entry": removed_marketplace_entry,
        "removed_hook_entry": removed_hook_entry,
        "plugin_root": str(plugin_root),
        "marketplace_path": str(marketplace_path),
        "hooks_path": str(hooks_path),
    }


def main() -> int:
    args = parse_args()
    result = uninstall_home_plugin(home_root_from_args(args))
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
