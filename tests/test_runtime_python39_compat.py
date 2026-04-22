import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


TESTS_DIR = Path(__file__).resolve().parent
PLUGIN_ROOT = TESTS_DIR.parent
BOOTSTRAP = PLUGIN_ROOT / "scripts" / "bootstrap_workspace.py"
RUN_WORKSPACE_CLI = PLUGIN_ROOT / "scripts" / "run_workspace_cli.py"


class RuntimePython39CompatTests(unittest.TestCase):
    def test_start_command_runs_without_tomllib(self):
        with tempfile.TemporaryDirectory() as workspace_root:
            workspace = Path(workspace_root)

            bootstrap = subprocess.run(
                [sys.executable, str(BOOTSTRAP), str(workspace)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(bootstrap.returncode, 0, bootstrap.stderr)

            started = subprocess.run(
                [
                    sys.executable,
                    str(RUN_WORKSPACE_CLI),
                    str(workspace),
                    "start",
                    "--prompt",
                    "Finish the task.",
                    "--completion-promise",
                    "DONE",
                    "--max-iterations",
                    "3",
                ],
                capture_output=True,
                text=True,
            )

            self.assertEqual(started.returncode, 0, started.stderr)
            self.assertIn('"completion_promise": "DONE"', started.stdout)
            self.assertIn('"iteration": 1', started.stdout)


if __name__ == "__main__":
    unittest.main()
