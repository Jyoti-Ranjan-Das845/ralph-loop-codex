from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path


TESTS_DIR = Path(__file__).resolve().parent
PLUGIN_ROOT = TESTS_DIR.parent
INSTALLER = PLUGIN_ROOT / "scripts" / "install_home_plugin.py"
UNINSTALLER = PLUGIN_ROOT / "scripts" / "uninstall_home_plugin.py"


class HomeInstallTests(unittest.TestCase):
    def run_installer(self, home_root: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["python3", str(INSTALLER), "--home", str(home_root), "--source-root", str(PLUGIN_ROOT)],
            text=True,
            capture_output=True,
            check=False,
        )

    def run_uninstaller(self, home_root: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["python3", str(UNINSTALLER), "--home", str(home_root)],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_home_install_copies_plugin_and_merges_marketplace(self) -> None:
        with tempfile.TemporaryDirectory() as home_text:
            home_root = Path(home_text)
            marketplace_path = home_root / ".agents" / "plugins" / "marketplace.json"
            marketplace_path.parent.mkdir(parents=True, exist_ok=True)
            marketplace_path.write_text(
                json.dumps(
                    {
                        "name": "existing-marketplace",
                        "interface": {"displayName": "Existing"},
                        "plugins": [
                            {
                                "name": "other-plugin",
                                "source": {"source": "local", "path": "./.codex/plugins/other-plugin"},
                                "policy": {
                                    "installation": "AVAILABLE",
                                    "authentication": "ON_INSTALL",
                                },
                                "category": "Productivity",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            result = self.run_installer(home_root)
            self.assertEqual(result.returncode, 0, result.stderr)

            installed_plugin = home_root / ".codex" / "plugins" / "ralph-loop" / ".codex-plugin" / "plugin.json"
            self.assertTrue(installed_plugin.exists())

            marketplace = json.loads(marketplace_path.read_text(encoding="utf-8"))
            self.assertEqual(marketplace["name"], "existing-marketplace")
            self.assertEqual(marketplace["interface"]["displayName"], "Existing")
            plugin_names = [entry["name"] for entry in marketplace["plugins"]]
            self.assertIn("other-plugin", plugin_names)
            self.assertIn("ralph-loop", plugin_names)

            ralph_entry = next(entry for entry in marketplace["plugins"] if entry["name"] == "ralph-loop")
            self.assertEqual(ralph_entry["source"]["path"], "./.codex/plugins/ralph-loop")

            config_text = (home_root / ".codex" / "config.toml").read_text(encoding="utf-8")
            self.assertIn("codex_hooks = true", config_text)

            hooks_data = json.loads((home_root / ".codex" / "hooks.json").read_text(encoding="utf-8"))
            commands = [
                entry["command"]
                for group in hooks_data["hooks"]["Stop"]
                for entry in group["hooks"]
            ]
            expected = f'python3 "{(home_root / ".codex" / "plugins" / "ralph-loop" / "runtime" / "stop_hook.py").resolve()}"'
            self.assertIn(expected, commands)

    def test_home_uninstall_removes_plugin_and_marketplace_entry(self) -> None:
        with tempfile.TemporaryDirectory() as home_text:
            home_root = Path(home_text)
            install = self.run_installer(home_root)
            self.assertEqual(install.returncode, 0, install.stderr)

            uninstall = self.run_uninstaller(home_root)
            self.assertEqual(uninstall.returncode, 0, uninstall.stderr)

            self.assertFalse((home_root / ".codex" / "plugins" / "ralph-loop").exists())

            marketplace = json.loads(
                (home_root / ".agents" / "plugins" / "marketplace.json").read_text(encoding="utf-8")
            )
            self.assertNotIn("ralph-loop", [entry["name"] for entry in marketplace["plugins"]])

            hooks_data = json.loads((home_root / ".codex" / "hooks.json").read_text(encoding="utf-8"))
            commands = [
                entry["command"]
                for group in hooks_data.get("hooks", {}).get("Stop", [])
                for entry in group.get("hooks", [])
            ]
            self.assertFalse(any("ralph-loop" in command for command in commands))


if __name__ == "__main__":
    unittest.main()
