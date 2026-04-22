import argparse
import json
import os
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - exercised on Python < 3.11
    tomllib = None

from .paths import (
    codex_config_path,
    codex_hooks_path,
    normalize_workspace_root,
    source_runtime_root,
    source_stop_hook_path,
    state_path,
)
from .state import build_loop_state, delete_state_file, load_state_or_cleanup, save_state_file
from .workspace import install_workspace, stop_hook_command


class ConfigParseError(ValueError):
    pass


def _load_codex_config(path):
    text = path.read_text(encoding="utf-8")

    if tomllib is not None:
        try:
            return tomllib.loads(text)
        except tomllib.TOMLDecodeError as exc:
            raise ConfigParseError(str(exc)) from exc

    current_section = None
    config = {}
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("["):
            if not line.endswith("]"):
                raise ConfigParseError(f"line {line_number}: malformed section header")
            current_section = line[1:-1].strip()
            if not current_section:
                raise ConfigParseError(f"line {line_number}: empty section header")
            config.setdefault(current_section, {})
            continue
        if "=" not in line or current_section is None:
            continue

        key, value = [part.strip() for part in line.split("=", 1)]
        if not key:
            raise ConfigParseError(f"line {line_number}: missing key")
        if value.lower() == "true":
            parsed = True
        elif value.lower() == "false":
            parsed = False
        else:
            parsed = value.strip().strip('"').strip("'")

        section = config.setdefault(current_section, {})
        if not isinstance(section, dict):
            raise ConfigParseError(f"line {line_number}: invalid section state")
        section[key] = parsed

    return config


def start_loop(workspace_root, prompt, max_iterations=0, completion_promise=None, started_at=None):
    state = build_loop_state(
        workspace_root,
        prompt,
        max_iterations=max_iterations,
        completion_promise=completion_promise,
        started_at=started_at,
    )
    save_state_file(state)
    return state


def cancel_loop(workspace_root):
    return delete_state_file(workspace_root)


def status_loop(workspace_root):
    state, had_corruption = load_state_or_cleanup(workspace_root)
    if state is None:
        issues = ["corrupted_state_cleaned"] if had_corruption else []
        return {
            "active": False,
            "issues": issues,
            "state": None,
        }

    return {
        "active": state.active,
        "issues": [],
        "state": state.to_dict(),
    }


def doctor_loop(workspace_root):
    workspace_root = normalize_workspace_root(workspace_root)
    issues = []
    messages = []

    config_path = codex_config_path()
    hooks_path = codex_hooks_path()
    runtime_root = source_runtime_root()
    cli_path = runtime_root / "cli.py"
    hook_path = source_stop_hook_path()
    package_init = runtime_root / "ralph_loop" / "__init__.py"

    if not config_path.exists():
        issues.append("missing_codex_config")
        messages.append(f"Create {config_path} and enable [features] codex_hooks = true.")
    else:
        try:
            config = _load_codex_config(config_path)
        except (ConfigParseError, OSError):
            issues.append("invalid_codex_config")
            messages.append(f"Fix {config_path} so it contains valid TOML with [features] codex_hooks = true.")
        else:
            if config.get("features", {}).get("codex_hooks") is not True:
                issues.append("codex_hooks_disabled")
                messages.append(f"Enable hooks in {config_path}: [features] codex_hooks = true")

    if not cli_path.exists():
        issues.append("missing_runtime_cli")
        messages.append(f"Install Ralph Loop so {cli_path} exists.")
    if not hook_path.exists():
        issues.append("missing_runtime_stop_hook")
        messages.append(f"Install Ralph Loop so {hook_path} exists.")
    if not package_init.exists():
        issues.append("missing_runtime_package")
        messages.append(f"Install Ralph Loop so {package_init} exists.")
    if not hooks_path.exists():
        issues.append("missing_global_hooks_config")
        messages.append(f"Install or merge the Ralph Loop Stop hook into {hooks_path}.")
    else:
        try:
            hooks_data = json.loads(hooks_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            issues.append("invalid_hooks_config")
            messages.append(f"Fix invalid JSON in {hooks_path}.")
        else:
            expected_command = stop_hook_command(workspace_root=None)
            commands = [
                entry.get("command")
                for group in hooks_data.get("hooks", {}).get("Stop", [])
                if isinstance(group, dict)
                for entry in group.get("hooks", [])
                if isinstance(entry, dict)
            ]
            if expected_command not in commands:
                issues.append("stop_hook_not_installed")
                messages.append(f"Add the Ralph Loop Stop hook command to {hooks_path}.")

    state_status = status_loop(workspace_root)
    issues.extend(state_status["issues"])

    return {
        "ok": not issues,
        "issues": issues,
        "messages": messages,
        "paths": {
            "cli": str(cli_path),
            "config": str(config_path),
            "hooks": str(hooks_path),
            "state": str(state_path(workspace_root)),
            "stop_hook": str(hook_path),
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ralph-loop")
    parser.add_argument(
        "--workspace-root",
        default=".",
        help="Workspace root that contains .codex/ralph-loop",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    start_parser = subparsers.add_parser("start")
    start_prompt = start_parser.add_mutually_exclusive_group(required=True)
    start_prompt.add_argument("--prompt")
    start_prompt.add_argument("--prompt-file")
    start_parser.add_argument("--max-iterations", type=int, default=0)
    start_parser.add_argument("--completion-promise")

    subparsers.add_parser("cancel")
    subparsers.add_parser("status")
    subparsers.add_parser("doctor")
    install_parser = subparsers.add_parser("install")
    install_parser.add_argument("--python-command", default="python3")

    args = parser.parse_args(argv)
    workspace_root = args.workspace_root

    if args.command == "install":
        result = install_workspace(workspace_root, python_command=args.python_command)
    elif args.command == "start":
        prompt = args.prompt
        if args.prompt_file:
            prompt = Path(args.prompt_file).read_text(encoding="utf-8")
        result = start_loop(
            workspace_root,
            prompt,
            max_iterations=args.max_iterations,
            completion_promise=args.completion_promise,
        ).to_dict()
    elif args.command == "cancel":
        result = {"cancelled": cancel_loop(workspace_root)}
    elif args.command == "status":
        result = status_loop(workspace_root)
    else:
        result = doctor_loop(workspace_root)

    print(json.dumps(result, indent=2, sort_keys=True))
    if args.command == "doctor" and not result["ok"]:
        return 1
    return 0
