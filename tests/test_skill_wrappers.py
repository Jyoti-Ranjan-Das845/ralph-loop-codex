from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


TESTS_DIR = Path(__file__).resolve().parent
PLUGIN_ROOT = TESTS_DIR.parent
START_WRAPPER = PLUGIN_ROOT / "skills" / "start-ralph-loop" / "scripts" / "run.sh"
CANCEL_WRAPPER = PLUGIN_ROOT / "skills" / "cancel-ralph-loop" / "scripts" / "run.sh"
DOCTOR_WRAPPER = PLUGIN_ROOT / "skills" / "doctor-ralph-loop" / "scripts" / "run.sh"


def write_fake_cli(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "#!/usr/bin/env python3",
                "import json",
                "import sys",
                'print(json.dumps({"argv": sys.argv[1:]}))',
            ]
        )
        + "\n",
        encoding="utf-8",
    )


class SkillWrapperTests(unittest.TestCase):
    def run_wrapper(self, wrapper: Path, workspace: Path, codex_home: Path, *args: str) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["RALPH_LOOP_CODEX_HOME"] = str(codex_home)
        return subprocess.run(
            ["bash", str(wrapper), *args],
            cwd=workspace,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_wrappers_prefer_installed_plugin_runtime(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text, tempfile.TemporaryDirectory() as home_text:
            workspace = Path(workspace_text)
            codex_home = Path(home_text)
            fake_cli = codex_home / "plugins" / "ralph-loop" / "runtime" / "cli.py"
            write_fake_cli(fake_cli)

            scenarios = [
                (START_WRAPPER, "start", ("--prompt", "Loop safely")),
                (CANCEL_WRAPPER, "cancel", ()),
                (DOCTOR_WRAPPER, "doctor", ()),
            ]

            for wrapper, command, extra_args in scenarios:
                with self.subTest(wrapper=wrapper.name, command=command):
                    result = self.run_wrapper(wrapper, workspace, codex_home, *extra_args)
                    self.assertEqual(result.returncode, 0, result.stderr)

                    payload = json.loads(result.stdout)
                    self.assertEqual(
                        payload["argv"][:3],
                        ["--workspace-root", str(workspace.resolve()), command],
                    )


if __name__ == "__main__":
    unittest.main()
