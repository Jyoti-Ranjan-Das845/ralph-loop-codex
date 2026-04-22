#!/usr/bin/env python3

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the installed Ralph Loop workspace CLI.",
    )
    parser.add_argument(
        "workspace",
        nargs="?",
        default=".",
        help="Workspace root containing .codex/ralph-loop.",
    )
    parser.add_argument(
        "command",
        help="Workspace CLI subcommand to execute, such as start, cancel, or doctor.",
    )
    parser.add_argument("command_args", nargs=argparse.REMAINDER)
    return parser.parse_args()


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def launcher_for(path: Path) -> list[str]:
    if path.suffix == ".py":
        return ["python3", str(path)]
    if path.suffix in {".sh", ".bash"}:
        return ["bash", str(path)]
    if os.access(path, os.X_OK):
        return [str(path)]

    try:
        first_line = path.read_text(encoding="utf-8").splitlines()[0]
    except (IndexError, OSError, UnicodeDecodeError):
        first_line = ""

    if "python" in first_line:
        return ["python3", str(path)]
    if "bash" in first_line or "sh" in first_line:
        return ["bash", str(path)]
    return [str(path)]


def find_cli(runtime_root: Path) -> Path:
    candidates = [
        runtime_root / "cli.py",
        runtime_root / "bin" / "ralph-loop",
        runtime_root / "bin" / "ralph-loop.sh",
        runtime_root / "bin" / "ralph-loop.py",
        runtime_root / "ralph-loop",
        runtime_root / "ralph-loop.sh",
        runtime_root / "ralph-loop.py",
        runtime_root / "cli" / "ralph-loop",
        runtime_root / "cli" / "ralph-loop.sh",
        runtime_root / "cli" / "ralph-loop.py",
        runtime_root / "scripts" / "ralph-loop",
        runtime_root / "scripts" / "ralph-loop.sh",
        runtime_root / "scripts" / "ralph-loop.py",
    ]

    for candidate in candidates:
        if candidate.is_file():
            return candidate

    fallback_names = {
        "ralph-loop",
        "ralph-loop.sh",
        "ralph-loop.py",
        "ralph_loop.py",
        "cli",
        "cli.sh",
        "cli.py",
    }
    matches = sorted(
        path for path in runtime_root.rglob("*") if path.is_file() and path.name in fallback_names
    )
    if matches:
        return matches[0]

    searched = "\n".join(f"  - {candidate}" for candidate in candidates)
    fail(
        "could not find an installed Ralph Loop CLI under "
        f"{runtime_root}.\nSearched:\n{searched}"
    )
    raise AssertionError("unreachable")


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    runtime_root = workspace / ".codex" / "ralph-loop"
    command_args = list(args.command_args)
    if command_args and command_args[0] == "--":
        command_args = command_args[1:]

    if not workspace.is_dir():
        fail(f"workspace does not exist: {workspace}")
    if not runtime_root.is_dir():
        fail(
            f"Ralph Loop is not installed in {workspace}. "
            "Run the start skill first to bootstrap this workspace."
        )

    cli_path = find_cli(runtime_root)
    argv = launcher_for(cli_path) + ["--workspace-root", str(workspace), args.command] + command_args
    completed = subprocess.run(argv, cwd=workspace)
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
