#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path


PLUGIN_NAME = "ralph-loop"
MARKETPLACE_NAME = "personal-local-plugins"
MARKETPLACE_DISPLAY_NAME = "Personal Local Plugins"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Install the Ralph Loop plugin into the current user's Codex plugin directories.",
    )
    parser.add_argument(
        "--home",
        help="Override the target home directory for testing.",
    )
    parser.add_argument(
        "--source-root",
        help="Override the source plugin root. Defaults to this script's plugin root.",
    )
    return parser.parse_args()


def plugin_root_from_args(args: argparse.Namespace) -> Path:
    if args.source_root:
        return Path(args.source_root).expanduser().resolve()
    return Path(__file__).resolve().parents[1]


def home_root_from_args(args: argparse.Namespace) -> Path:
    if args.home:
        return Path(args.home).expanduser().resolve()
    return Path.home().resolve()


def ignored(path: Path) -> bool:
    return path.name in {"__pycache__", ".pytest_cache", ".DS_Store", ".git"}


def copy_plugin_tree(source_root: Path, home_root: Path) -> Path:
    target_root = home_root / ".codex" / "plugins" / PLUGIN_NAME
    if target_root.exists():
        shutil.rmtree(target_root)

    shutil.copytree(
        source_root,
        target_root,
        ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".DS_Store", ".git"),
    )
    return target_root


def default_marketplace() -> dict[str, object]:
    return {
        "name": MARKETPLACE_NAME,
        "interface": {
            "displayName": MARKETPLACE_DISPLAY_NAME,
        },
        "plugins": [],
    }


def load_marketplace(path: Path) -> dict[str, object]:
    if not path.exists():
        return default_marketplace()

    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("marketplace file must contain a JSON object")

    data.setdefault("name", MARKETPLACE_NAME)
    interface = data.setdefault("interface", {})
    if not isinstance(interface, dict):
        raise ValueError("marketplace interface must be an object")
    interface.setdefault("displayName", MARKETPLACE_DISPLAY_NAME)

    plugins = data.setdefault("plugins", [])
    if not isinstance(plugins, list):
        raise ValueError("marketplace plugins must be an array")
    return data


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


def plugin_entry() -> dict[str, object]:
    return {
        "name": PLUGIN_NAME,
        "source": {
            "source": "local",
            "path": f"./.codex/plugins/{PLUGIN_NAME}",
        },
        "policy": {
            "installation": "AVAILABLE",
            "authentication": "ON_INSTALL",
        },
        "category": "Productivity",
    }


def hook_command_for(home_root: Path) -> str:
    stop_hook = (home_root / ".codex" / "plugins" / PLUGIN_NAME / "runtime" / "stop_hook.py").resolve()
    return f'python3 "{stop_hook}"'


def merge_home_hooks(home_root: Path) -> Path:
    hooks_path = home_root / ".codex" / "hooks.json"
    if hooks_path.exists():
        payload = json.loads(hooks_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("hooks file must contain a JSON object")
    else:
        payload = {}

    hooks = payload.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError("hooks field must be an object")

    stop_groups = hooks.setdefault("Stop", [])
    if not isinstance(stop_groups, list):
        raise ValueError("Stop hooks must be an array")

    command = hook_command_for(home_root)
    for group in stop_groups:
        if not isinstance(group, dict):
            continue
        entries = group.get("hooks")
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if isinstance(entry, dict) and entry.get("type") == "command" and entry.get("command") == command:
                write_json(hooks_path, payload)
                return hooks_path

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
    write_json(hooks_path, payload)
    return hooks_path


def merge_marketplace(home_root: Path) -> Path:
    marketplace_path = home_root / ".agents" / "plugins" / "marketplace.json"
    marketplace = load_marketplace(marketplace_path)
    plugins = marketplace["plugins"]
    assert isinstance(plugins, list)

    replacement = plugin_entry()
    for index, existing in enumerate(plugins):
        if isinstance(existing, dict) and existing.get("name") == PLUGIN_NAME:
            plugins[index] = replacement
            break
    else:
        plugins.append(replacement)

    write_json(marketplace_path, marketplace)
    return marketplace_path


def ensure_codex_hooks_enabled(home_root: Path) -> Path:
    config_path = home_root / ".codex" / "config.toml"
    config_path.parent.mkdir(parents=True, exist_ok=True)

    if not config_path.exists():
        config_path.write_text("[features]\ncodex_hooks = true\n", encoding="utf-8")
        return config_path

    lines = config_path.read_text(encoding="utf-8").splitlines()

    features_start = None
    for index, line in enumerate(lines):
        if line.strip() == "[features]":
            features_start = index
            break

    if features_start is None:
        if lines and lines[-1].strip():
            lines.append("")
        lines.extend(["[features]", "codex_hooks = true"])
        config_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return config_path

    features_end = len(lines)
    for index in range(features_start + 1, len(lines)):
        stripped = lines[index].strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            features_end = index
            break

    for index in range(features_start + 1, features_end):
        if lines[index].strip().startswith("codex_hooks"):
            lines[index] = "codex_hooks = true"
            config_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return config_path

    lines.insert(features_start + 1, "codex_hooks = true")
    config_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return config_path


def install_home_plugin(home_root: Path, source_root: Path) -> dict[str, str]:
    copied_plugin = copy_plugin_tree(source_root, home_root)
    marketplace_path = merge_marketplace(home_root)
    config_path = ensure_codex_hooks_enabled(home_root)
    hooks_path = merge_home_hooks(home_root)
    return {
        "plugin_root": str(copied_plugin),
        "marketplace_path": str(marketplace_path),
        "config_path": str(config_path),
        "hooks_path": str(hooks_path),
    }


def main() -> int:
    args = parse_args()
    source_root = plugin_root_from_args(args)
    home_root = home_root_from_args(args)
    result = install_home_plugin(home_root, source_root)
    print(json.dumps(result, indent=2, sort_keys=True))
    print(
        "Restart Codex, then open Plugins and install or refresh Ralph Loop from your personal "
        "marketplace so Codex picks up the updated installed plugin files."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
