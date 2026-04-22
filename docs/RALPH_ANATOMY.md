# Claude Ralph Anatomy

Claude Ralph, as implemented in `plugins/ralph-wiggum`, is a self-referential loop built from four pieces:

1. A user-facing command surface: `/ralph-loop`, `/cancel-ralph`, and `/help`.
2. A repo-local state file: `.claude/ralph-loop.local.md`.
3. A `Stop` hook: `hooks/stop-hook.sh`.
4. A completion contract: `<promise>...</promise>`.

## Behavior

- The loop starts with one prompt and keeps reusing the same prompt text.
- Each pass reads the latest assistant transcript output from the hook payload.
- The hook checks the iteration counter and optional max-iteration cap.
- If the completion promise appears exactly in the assistant output, the loop stops.
- If the state file is missing, malformed, or the transcript cannot be read, the hook stops and cleans up.
- If the loop is still active, the hook blocks exit and feeds the same prompt back for another pass.

## Operational Shape

- The prompt is the stable unit of work.
- Files carry progress across iterations.
- The stop hook is the control point, not the chat UI.
- The loop is deterministic about exit conditions, but the work inside each pass is iterative and open-ended.

## Failure Modes

- Corrupted state file: stop and reset.
- Missing transcript: stop and reset.
- Max iterations reached: stop and remove the state file.
- No completion promise set: loop can continue indefinitely.
