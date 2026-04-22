---
name: ralph-loop-help
description: Explain how Ralph Loop works in Codex desktop, including the installed plugin runtime, the global Stop hook, completion promises, and operational limits.
---

# Ralph Loop Help

Explain Ralph Loop in clear operational terms:

- `@Ralph Loop` or `$start-ralph-loop` should use the installed plugin runtime under `~/.codex/plugins/ralph-loop`.
- For the strict startup path, prefer `$start-ralph-loop`.
- The personal install flow installs a global `Stop` hook in `~/.codex/hooks.json`.
- Starting Ralph Loop writes `.codex/ralph-loop/state.json` in the active workspace.
- Ralph Loop keeps reusing the same task until its completion promise is true, the runtime decides the loop is done, or the user cancels it.

State the completion contract plainly:

- A completion promise is an exact statement the loop is allowed to satisfy.
- It must only be emitted when it is genuinely true.
- A finite iteration cap is safer than an open-ended loop.

State the limits plainly:

- Ralph Loop only affects the workspace whose state file is active.
- It depends on the installed plugin runtime being present and on the global `Stop` hook being loaded by Codex.
- It cannot guarantee success on vague tasks, missing prerequisites, or promises that are impossible to verify.

State the failure rule plainly:

- If the session says the plugin is unavailable, not callable, or that it is falling back to manual/direct execution, Ralph Loop is not running.
- In that case, stop and report the failure instead of doing the work directly.

When helpful, point the user to:

- `$start-ralph-loop` to install and start
- `$doctor-ralph-loop` to verify the install
- `$cancel-ralph-loop` to stop an active loop
