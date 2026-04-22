from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = PROJECT_ROOT / "scripts" / "bootstrap_workspace.py"


class BootstrapTests(unittest.TestCase):
    def run_bootstrap(self, workspace: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["python3", str(BOOTSTRAP), "--workspace-root", str(workspace)],
            cwd=PROJECT_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_bootstrap_copies_runtime_and_merges_hooks_idempotently(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            first = self.run_bootstrap(workspace)
            self.assertEqual(first.returncode, 0, first.stderr)
            second = self.run_bootstrap(workspace)
            self.assertEqual(second.returncode, 0, second.stderr)

            runtime_dir = workspace / ".codex" / "ralph-loop"
            self.assertTrue((runtime_dir / "cli.py").exists())
            self.assertTrue((runtime_dir / "stop_hook.py").exists())

            hooks_doc = json.loads((workspace / ".codex" / "hooks.json").read_text(encoding="utf-8"))
            stop_entries = hooks_doc["hooks"]["Stop"]
            expected_command = f'python3 "{(workspace / ".codex" / "ralph-loop" / "stop_hook.py").resolve()}"'
            matching = [
                hook
                for entry in stop_entries
                for hook in entry.get("hooks", [])
                if hook.get("command") == expected_command
            ]
            self.assertEqual(len(matching), 1)

    def test_bootstrap_preserves_existing_stop_hooks(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            hooks_path = workspace / ".codex" / "hooks.json"
            hooks_path.parent.mkdir(parents=True, exist_ok=True)
            hooks_path.write_text(
                json.dumps(
                    {
                        "hooks": {
                            "Stop": [
                                {
                                    "hooks": [
                                        {
                                            "type": "command",
                                            "command": "python3 existing_stop.py",
                                        }
                                    ]
                                }
                            ]
                        }
                    }
                ),
                encoding="utf-8",
            )
            result = self.run_bootstrap(workspace)
            self.assertEqual(result.returncode, 0, result.stderr)

            hooks_doc = json.loads(hooks_path.read_text(encoding="utf-8"))
            commands = [
                hook["command"]
                for entry in hooks_doc["hooks"]["Stop"]
                for hook in entry.get("hooks", [])
            ]
            expected_command = f'python3 "{(workspace / ".codex" / "ralph-loop" / "stop_hook.py").resolve()}"'
            self.assertIn("python3 existing_stop.py", commands)
            self.assertIn(expected_command, commands)


if __name__ == "__main__":
    unittest.main()
