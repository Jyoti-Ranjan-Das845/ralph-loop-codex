#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Install Ralph Loop runtime files into a workspace.",
    )
    parser.add_argument(
        "workspace",
        nargs="?",
        default=None,
        help="Workspace root to install into. Defaults to the current directory.",
    )
    parser.add_argument("--workspace-root", dest="workspace_root")
    parser.add_argument("--plugin-root", help=argparse.SUPPRESS)
    return parser.parse_args()


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def copy_runtime(runtime_dir: Path, target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    copied = False

    for source in sorted(runtime_dir.iterdir()):
        copied = True
        destination = target_dir / source.name
        if source.is_dir():
            shutil.copytree(
                source,
                destination,
                dirs_exist_ok=True,
                copy_function=shutil.copy,
            )
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, destination)

    if not copied:
        fail(f"runtime directory is empty: {runtime_dir}")


def normalize_command(command: str) -> str:
    return command.strip().strip('"').replace("\\", "/").lstrip("./")


def entry_has_command(entry: object, expected_command: str) -> bool:
    if isinstance(entry, dict):
        command = entry.get("command")
        if isinstance(command, str) and normalize_command(command) == normalize_command(
            expected_command
        ):
            return True

        hooks = entry.get("hooks")
        if isinstance(hooks, list):
            return any(entry_has_command(child, expected_command) for child in hooks)

    if isinstance(entry, list):
        return any(entry_has_command(child, expected_command) for child in entry)

    return False


def build_command(script_path: Path, workspace: Path) -> str:
    del workspace
    return f'python3 "{script_path.resolve()}"'


def resolve_stop_hook(workspace: Path, install_dir: Path) -> Path:
    candidates = [
        install_dir / "stop_hook.py",
        install_dir / "hooks" / "stop-hook.sh",
        install_dir / "stop-hook.sh",
        install_dir / "hooks" / "stop-hook.py",
        install_dir / "stop-hook.py",
        install_dir / "hooks" / "stop-hook",
        install_dir / "stop-hook",
    ]

    for candidate in candidates:
        if candidate.is_file():
            return candidate

    recursive_candidates = sorted(
        path
        for path in install_dir.rglob("*")
        if path.is_file() and path.name in {"stop_hook.py", "stop-hook", "stop-hook.sh", "stop-hook.py"}
    )
    if recursive_candidates:
        return recursive_candidates[0]

    fail(
        "installed runtime does not contain a Stop hook script under "
        f"{install_dir}. Expected a stop-hook file in the runtime payload."
    )
    raise AssertionError("unreachable")


def load_hooks(path: Path) -> dict:
    if not path.exists():
        return {}

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"invalid JSON in {path}: {exc}")

    if not isinstance(data, dict):
        fail(f"{path} must contain a top-level JSON object")
    return data


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=path.parent,
        delete=False,
    ) as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")
        temp_path = Path(handle.name)

    temp_path.replace(path)


def merge_stop_hook(hooks_path: Path, command: str) -> bool:
    data = load_hooks(hooks_path)
    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        fail(f"{hooks_path} field 'hooks' must be a JSON object")

    stop_entries = hooks.setdefault("Stop", [])
    if not isinstance(stop_entries, list):
        fail(f"{hooks_path} field 'hooks.Stop' must be a JSON array")

    if any(entry_has_command(entry, command) for entry in stop_entries):
        write_json(hooks_path, data)
        return False

    stop_entries.append(
        {
            "hooks": [
                {
                    "type": "command",
                    "command": command,
                }
            ]
        }
    )
    write_json(hooks_path, data)
    return True


def main() -> int:
    args = parse_args()

    script_dir = Path(__file__).resolve().parent
    plugin_root = Path(args.plugin_root).resolve() if args.plugin_root else script_dir.parent
    workspace_value = args.workspace_root or args.workspace or "."
    workspace = Path(workspace_value).resolve()
    runtime_dir = plugin_root / "runtime"
    install_dir = workspace / ".codex" / "ralph-loop"
    hooks_path = workspace / ".codex" / "hooks.json"

    if not workspace.is_dir():
        fail(f"workspace does not exist: {workspace}")
    if not runtime_dir.is_dir():
        fail(
            "runtime payload is missing. Expected files under "
            f"{runtime_dir}. Bootstrap can run once the runtime tree exists."
        )

    copy_runtime(runtime_dir, install_dir)
    stop_hook = resolve_stop_hook(workspace, install_dir)
    hook_command = build_command(stop_hook, workspace)
    merged = merge_stop_hook(hooks_path, hook_command)

    print(f"Installed Ralph Loop runtime to {install_dir}")
    print(f"Stop hook command: {hook_command}")
    if merged:
        print(f"Updated hooks config: {hooks_path}")
    else:
        print(f"Stop hook already present in {hooks_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
