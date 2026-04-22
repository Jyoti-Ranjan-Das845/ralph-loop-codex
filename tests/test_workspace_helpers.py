import sys
import unittest
from pathlib import Path


TESTS_DIR = Path(__file__).resolve().parent
RUNTIME_DIR = TESTS_DIR.parent / "runtime"
sys.path.insert(0, str(RUNTIME_DIR))

from ralph_loop.workspace import merge_stop_hook_config


class WorkspaceHelperTests(unittest.TestCase):
    def test_hook_merge_is_idempotent(self):
        hook_command = 'python3 "/tmp/ralph-loop/.codex/ralph-loop/stop_hook.py"'
        existing = {
            "hooks": {
                "PostToolUse": [
                    {
                        "hooks": [
                            {
                                "type": "command",
                                "command": "python3 .codex/some-other-hook.py",
                            }
                        ]
                    }
                ]
            }
        }

        merged_once = merge_stop_hook_config(
            existing,
            hook_command,
        )
        merged_twice = merge_stop_hook_config(
            merged_once,
            hook_command,
        )

        self.assertEqual(merged_once, merged_twice)
        self.assertEqual(
            merged_twice["hooks"]["PostToolUse"][0]["hooks"][0]["command"],
            "python3 .codex/some-other-hook.py",
        )

        commands = [
            entry["command"]
            for group in merged_twice["hooks"]["Stop"]
            for entry in group["hooks"]
        ]
        self.assertEqual(commands.count(hook_command), 1)


if __name__ == "__main__":
    unittest.main()
