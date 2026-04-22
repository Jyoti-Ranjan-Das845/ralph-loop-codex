from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
STOP_HOOK = PROJECT_ROOT / "runtime" / "stop_hook.py"


def write_state(workspace: Path, **overrides: object) -> Path:
    state = {
        "active": True,
        "iteration": 1,
        "max_iterations": 3,
        "completion_promise": None,
        "started_at": "2026-04-22T00:00:00Z",
        "prompt": "Do the task",
        "workspace_root": str(workspace.resolve()),
    }
    state.update(overrides)
    path = workspace / ".codex" / "ralph-loop" / "state.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state), encoding="utf-8")
    return path


def write_transcript(workspace: Path, lines: list[dict[str, object]]) -> Path:
    transcript = workspace / "transcript.jsonl"
    with transcript.open("w", encoding="utf-8") as handle:
        for line in lines:
            handle.write(json.dumps(line))
            handle.write("\n")
    return transcript


class StopHookTests(unittest.TestCase):
    def run_hook(self, workspace: Path, payload: dict[str, object]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["python3", str(STOP_HOOK)],
            cwd=workspace,
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=False,
        )

    def test_inactive_state_allows_stop(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            result = self.run_hook(
                workspace,
                {
                    "cwd": str(workspace),
                    "transcript_path": None,
                    "stop_hook_active": False,
                    "last_assistant_message": "Still working",
                },
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "")

    def test_active_state_blocks_and_reuses_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            state_path = write_state(workspace, prompt="Repeat this exact task")
            result = self.run_hook(
                workspace,
                {
                    "cwd": str(workspace),
                    "transcript_path": None,
                    "stop_hook_active": False,
                    "last_assistant_message": "Need one more pass",
                },
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            output = json.loads(result.stdout)
            self.assertEqual(output["decision"], "block")
            self.assertEqual(output["reason"], "Repeat this exact task")
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(state["iteration"], 2)

    def test_promise_match_clears_state_and_allows_stop(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            write_state(workspace, completion_promise="DONE")
            result = self.run_hook(
                workspace,
                {
                    "cwd": str(workspace),
                    "transcript_path": None,
                    "stop_hook_active": False,
                    "last_assistant_message": "<promise>DONE</promise>",
                },
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "")
            self.assertFalse((workspace / ".codex" / "ralph-loop" / "state.json").exists())

    def test_transcript_fallback_is_used_when_last_message_missing(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            write_state(workspace, prompt="Use transcript fallback")
            transcript = write_transcript(
                workspace,
                [
                    {
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "assistant",
                            "content": [{"type": "output_text", "text": "From transcript"}],
                        },
                    }
                ],
            )
            result = self.run_hook(
                workspace,
                {
                    "cwd": str(workspace),
                    "transcript_path": str(transcript),
                    "stop_hook_active": False,
                    "last_assistant_message": None,
                },
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            output = json.loads(result.stdout)
            self.assertEqual(output["decision"], "block")
            self.assertEqual(output["reason"], "Use transcript fallback")

    def test_stop_hook_active_guard_is_safe_when_state_missing(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            result = self.run_hook(
                workspace,
                {
                    "cwd": str(workspace),
                    "transcript_path": None,
                    "stop_hook_active": True,
                    "last_assistant_message": "Already continued",
                },
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "")

    def test_corrupted_state_is_cleaned_up(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            state_path = workspace / ".codex" / "ralph-loop" / "state.json"
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text('{"active": true, "iteration": "bad"}', encoding="utf-8")
            result = self.run_hook(
                workspace,
                {
                    "cwd": str(workspace),
                    "transcript_path": None,
                    "stop_hook_active": False,
                    "last_assistant_message": "Still working",
                },
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(state_path.exists())
            self.assertEqual(result.stdout.strip(), "")

    def test_max_iterations_clears_state_and_allows_stop(self) -> None:
        with tempfile.TemporaryDirectory() as workspace_text:
            workspace = Path(workspace_text)
            write_state(workspace, iteration=3, max_iterations=3)
            result = self.run_hook(
                workspace,
                {
                    "cwd": str(workspace),
                    "transcript_path": None,
                    "stop_hook_active": False,
                    "last_assistant_message": "Still working",
                },
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((workspace / ".codex" / "ralph-loop" / "state.json").exists())
            self.assertEqual(result.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
