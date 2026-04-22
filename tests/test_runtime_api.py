import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


TESTS_DIR = Path(__file__).resolve().parent
RUNTIME_DIR = TESTS_DIR.parent / "runtime"
sys.path.insert(0, str(RUNTIME_DIR))

from ralph_loop.api import cancel_loop, doctor_loop, start_loop, status_loop
from ralph_loop.paths import source_stop_hook_path
from ralph_loop.state import load_state_file


class RuntimeApiTests(unittest.TestCase):
    def make_workspace(self):
        return tempfile.TemporaryDirectory()

    def test_state_lifecycle_uses_expected_schema(self):
        with self.make_workspace() as workspace_root:
            workspace = Path(workspace_root)
            started = start_loop(
                workspace,
                "Finish the task.",
                max_iterations=5,
                completion_promise="ship it",
                started_at="2026-04-22T00:00:00Z",
            )

            self.assertEqual(started.iteration, 1)
            self.assertEqual(started.max_iterations, 5)
            self.assertEqual(started.completion_promise, "ship it")

            saved_state = load_state_file(workspace)
            self.assertEqual(
                saved_state.to_dict(),
                {
                    "active": True,
                    "iteration": 1,
                    "max_iterations": 5,
                    "completion_promise": "ship it",
                    "started_at": "2026-04-22T00:00:00Z",
                    "prompt": "Finish the task.",
                    "workspace_root": str(workspace.resolve()),
                },
            )

            status = status_loop(workspace)
            self.assertTrue(status["active"])
            self.assertEqual(status["state"]["completion_promise"], "ship it")

            self.assertTrue(cancel_loop(workspace))
            self.assertFalse((workspace / ".codex" / "ralph-loop" / "state.json").exists())

            inactive_status = status_loop(workspace)
            self.assertFalse(inactive_status["active"])
            self.assertIsNone(inactive_status["state"])

    def test_doctor_reports_install_health(self):
        with self.make_workspace() as workspace_root:
            workspace = Path(workspace_root)
            with tempfile.TemporaryDirectory() as codex_home:
                config_root = Path(codex_home)
                (config_root / "config.toml").write_text("[features]\ncodex_hooks = true\n", encoding="utf-8")

                with mock.patch.dict(os.environ, {"RALPH_LOOP_CODEX_HOME": str(config_root)}, clear=False):
                    before = doctor_loop(workspace)
                    self.assertFalse(before["ok"])
                    self.assertGreaterEqual(len(before["issues"]), 1)
                    hooks_payload = {
                        "hooks": {
                            "Stop": [
                                {
                                    "hooks": [
                                        {
                                            "type": "command",
                                            "command": f'python3 "{source_stop_hook_path()}"',
                                        }
                                    ]
                                }
                            ]
                        }
                    }
                    (config_root / "hooks.json").write_text(json.dumps(hooks_payload), encoding="utf-8")

                    after = doctor_loop(workspace)
                    self.assertTrue(after["ok"])
                    self.assertEqual(after["issues"], [])

                    cli_path = Path(after["paths"]["cli"])
                    hook_path = Path(after["paths"]["stop_hook"])
                    hooks_path = config_root / "hooks.json"
                    package_init = cli_path.parent / "ralph_loop" / "__init__.py"

                    self.assertTrue(cli_path.exists())
                    self.assertTrue(hook_path.exists())
                    self.assertTrue(hooks_path.exists())
                    self.assertTrue(package_init.exists())

                    hooks_data = json.loads(hooks_path.read_text())
                    commands = [
                        entry["command"]
                        for group in hooks_data["hooks"]["Stop"]
                        for entry in group["hooks"]
                    ]
                    expected_command = f'python3 "{hook_path}"'
                    self.assertEqual(
                        commands,
                        [expected_command],
                    )


if __name__ == "__main__":
    unittest.main()
