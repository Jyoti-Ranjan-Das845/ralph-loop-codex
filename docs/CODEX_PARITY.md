# Codex Parity Matrix

| Claude primitive | Codex equivalent | Status |
| --- | --- | --- |
| `/ralph-loop` slash command | Codex desktop plugin entry point such as `@Ralph Loop` or the plugin action surface | Partial |
| `/cancel-ralph` slash command | Repo-local cancel path that removes the loop state file and lets the hook stop the cycle | Partial |
| `/help` command | Markdown docs and plugin description surfaced in the workspace | Partial |
| `hooks/stop-hook.sh` | Codex desktop `Stop` hook script wired through the installed personal hook config | Supported |
| Hook-configured `Stop` interception | `Stop` hook in `~/.codex/hooks.json` for the personal install flow | Supported |
| `.claude/ralph-loop.local.md` state file | Repo-local loop state file in the Codex workspace | Supported |
| `<promise>TEXT</promise>` completion contract | Same prompt-level completion contract, checked by the hook | Supported |
| Same prompt re-injected on exit | Same task prompt re-used by the hook on each pass | Supported |
| Claude transcript parsing | Codex hook payload parsing for the active transcript | Supported |
| Plugin-bundled runtime entrypoint | Skill wrappers prefer the installed runtime under `~/.codex/plugins/ralph-loop`, with plugin-relative fallback for development | Supported |

## Reading the Matrix

- `Supported` means the Codex version has a direct architectural match.
- `Partial` means the behavior exists, but the interaction surface is different.
- `Different` would mean the idea exists, but the mechanism is not a 1:1 port.
