from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLI = PROJECT_ROOT / "runtime" / "cli.py"
STOP_HOOK = PROJECT_ROOT / "runtime" / "stop_hook.py"


def write_config(home: Path, enabled: bool) -> None:
    config_dir = home
    config_dir.mkdir(parents=True, exist_ok=True)
    config_text = "[features]\n"
    config_text += f"codex_hooks = {'true' if enabled else 'false'}\n"
    (config_dir / "config.toml").write_text(config_text, encoding="utf-8")


class CliTests(unittest.TestCase):
    def run_cli(self, workspace: Path, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        merged_env = os.environ.copy()
        if env:
            merged_env.update(env)
        return subprocess.run(
            ["python3", str(CLI), *args],
            cwd=workspace,
            env=merged_env,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_start_creates_active_state(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            result = self.run_cli(
                workspace,
                "start",
                "--prompt",
                "Implement the feature",
                "--max-iterations",
                "7",
                "--completion-promise",
                "DONE",
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            state_path = workspace / ".codex" / "ralph-loop" / "state.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertTrue(state["active"])
            self.assertEqual(state["iteration"], 1)
            self.assertEqual(state["max_iterations"], 7)
            self.assertEqual(state["completion_promise"], "DONE")
            self.assertEqual(state["prompt"], "Implement the feature")
            self.assertEqual(state["workspace_root"], str(workspace.resolve()))

    def test_start_accepts_prompt_file(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            prompt_path = workspace / "prompt.txt"
            prompt_path.write_text("Solve the task safely.", encoding="utf-8")
            result = self.run_cli(
                workspace,
                "start",
                "--prompt-file",
                str(prompt_path),
                "--completion-promise",
                "DONE",
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            state = json.loads((workspace / ".codex" / "ralph-loop" / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["prompt"], "Solve the task safely.")

    def test_cancel_removes_state_file(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            self.run_cli(
                workspace,
                "start",
                "--prompt",
                "Fix the bug",
            )
            result = self.run_cli(workspace, "cancel")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((workspace / ".codex" / "ralph-loop" / "state.json").exists())

    def test_status_reports_inactive_when_state_missing(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            result = self.run_cli(workspace, "status")
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertFalse(payload["active"])
            self.assertIsNone(payload["state"])

    def test_doctor_reports_disabled_hooks(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text, tempfile.TemporaryDirectory() as home_text:
            workspace = Path(workspace_text)
            codex_home = Path(home_text)
            write_config(codex_home, enabled=False)
            (codex_home / "hooks.json").write_text(
                json.dumps(
                    {
                        "hooks": {
                            "Stop": [
                                {
                                    "hooks": [
                                        {
                                            "type": "command",
                                            "command": f'python3 "{STOP_HOOK}"',
                                        }
                                    ]
                                }
                            ]
                        }
                    }
                ),
                encoding="utf-8",
            )

            result = self.run_cli(
                workspace,
                "doctor",
                env={"RALPH_LOOP_CODEX_HOME": str(codex_home)},
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("codex_hooks = true", result.stdout)


if __name__ == "__main__":
    unittest.main()
