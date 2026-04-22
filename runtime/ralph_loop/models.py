from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class LoopState:
    active: bool
    iteration: int
    max_iterations: int
    completion_promise: Optional[str]
    started_at: str
    prompt: str
    workspace_root: str

    def to_dict(self):
        return {
            "active": self.active,
            "iteration": self.iteration,
            "max_iterations": self.max_iterations,
            "completion_promise": self.completion_promise,
            "started_at": self.started_at,
            "prompt": self.prompt,
            "workspace_root": self.workspace_root,
        }

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("state must be a JSON object")

        required_fields = {
            "active",
            "iteration",
            "max_iterations",
            "completion_promise",
            "started_at",
            "prompt",
            "workspace_root",
        }
        missing = required_fields.difference(data)
        if missing:
            raise ValueError(f"state missing fields: {sorted(missing)}")

        active = data["active"]
        iteration = data["iteration"]
        max_iterations = data["max_iterations"]
        completion_promise = data["completion_promise"]
        started_at = data["started_at"]
        prompt = data["prompt"]
        workspace_root = data["workspace_root"]

        if not isinstance(active, bool):
            raise ValueError("active must be a bool")
        if not isinstance(iteration, int) or iteration < 0:
            raise ValueError("iteration must be a non-negative int")
        if not isinstance(max_iterations, int) or max_iterations < 0:
            raise ValueError("max_iterations must be a non-negative int")
        if completion_promise is not None and not isinstance(completion_promise, str):
            raise ValueError("completion_promise must be null or a string")
        if not isinstance(started_at, str) or not started_at:
            raise ValueError("started_at must be a non-empty string")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt must be a non-empty string")
        if not isinstance(workspace_root, str) or not workspace_root:
            raise ValueError("workspace_root must be a non-empty string")

        return cls(
            active=active,
            iteration=iteration,
            max_iterations=max_iterations,
            completion_promise=completion_promise,
            started_at=started_at,
            prompt=prompt,
            workspace_root=workspace_root,
        )
