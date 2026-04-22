---
name: start-ralph-loop
description: Start Ralph Loop in the active workspace using the installed plugin runtime and global Stop hook. Use when the user invokes `@Ralph Loop` or `$start-ralph-loop`, wants Ralph Loop running here, or wants to begin a loop for the current task.
---

# Start Ralph Loop

Use this skill from the active workspace when the user wants Ralph Loop running here via `@Ralph Loop` or `$start-ralph-loop`.

## Workflow

1. If this session cannot use the Ralph Loop skill/plugin surface cleanly, stop and report that directly. Never fall back to manual task execution, partial execution, or "doing pass 1 directly".
2. If the user already provided the loop task, completion promise, and max-iteration cap, do not inspect the repo first. Run the wrapper immediately.
3. If those values are missing or ambiguous, ask only for the missing pieces.
4. If the prompt contains shell-sensitive characters like backticks, `$`, or `< >`, write it to a temporary file and use `--prompt-file` instead of inlining it.
5. Run the wrapper:

```bash
bash scripts/run.sh --prompt "Implement the task" --completion-promise "DONE" --max-iterations 20
```

6. The wrapper runs the installed plugin runtime with `start` and writes the loop state for the current workspace.
7. Return the CLI result and remind the user they can stop the loop with `$cancel-ralph-loop`.

## Notes

- Run this from the workspace root you want to control.
- The wrapper should prefer the canonical installed runtime under `~/.codex/plugins/ralph-loop` when it exists. Plugin-relative runtime lookup is fallback only for repo-local development.
- If the requested task files live in a different workspace root from the current thread, do not keep exploring. Tell the user the workspace roots do not match and ask them to start a new thread in the target workspace or run the wrapper manually from that workspace root.
- Never edit the Ralph Loop plugin bundle or files under `~/.codex/plugins/ralph-loop` or `~/.codex/plugins/cache/.../ralph-loop` during a test run. If startup fails because the plugin itself is broken, stop and report the failure instead of patching plugin code from the user thread.
- Never edit files outside the active target workspace unless the user explicitly asks for plugin development work.
- For the personal install flow, the global Stop hook must already be installed in `~/.codex/hooks.json` and loaded by Codex at app start.
- A valid Ralph run starts the loop and arms stop interception. If the session says it is "falling back", "executing directly", or "doing the first pass manually", that run is invalid and must stop immediately.
- The completion promise is checked against the assistant output tag `<promise>...</promise>`.
