import json
import os
import tempfile
from datetime import datetime, timezone

from .models import LoopState
from .paths import normalize_workspace_root, state_path


class CorruptedStateError(ValueError):
    pass


def default_started_at():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def build_loop_state(workspace_root, prompt, max_iterations=0, completion_promise=None, started_at=None):
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be a non-empty string")
    if not isinstance(max_iterations, int) or max_iterations < 0:
        raise ValueError("max_iterations must be a non-negative integer")
    if completion_promise is not None:
        if not isinstance(completion_promise, str):
            raise ValueError("completion_promise must be null or a string")
        completion_promise = completion_promise.strip() or None

    return LoopState(
        active=True,
        iteration=1,
        max_iterations=max_iterations,
        completion_promise=completion_promise,
        started_at=started_at or default_started_at(),
        prompt=prompt,
        workspace_root=str(normalize_workspace_root(workspace_root)),
    )


def save_state_file(state):
    path = state_path(state.workspace_root)
    path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=str(path.parent),
        delete=False,
    ) as handle:
        json.dump(state.to_dict(), handle, indent=2, sort_keys=True)
        handle.write("\n")
        temp_path = handle.name

    os.replace(temp_path, path)
    return path


def delete_state_file(workspace_root):
    path = state_path(workspace_root)
    if path.exists():
        path.unlink()
        return True
    return False


def load_state_file(workspace_root):
    path = state_path(workspace_root)
    if not path.exists():
        raise FileNotFoundError(path)

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        state = LoopState.from_dict(raw)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise CorruptedStateError(str(exc)) from exc

    expected_workspace = str(normalize_workspace_root(workspace_root))
    if state.workspace_root != expected_workspace:
        raise CorruptedStateError("workspace_root does not match the current workspace")

    return state


def load_state_or_none(workspace_root):
    try:
        return load_state_file(workspace_root)
    except FileNotFoundError:
        return None


def load_state_or_cleanup(workspace_root):
    try:
        return load_state_file(workspace_root), False
    except FileNotFoundError:
        return None, False
    except CorruptedStateError:
        delete_state_file(workspace_root)
        return None, True
