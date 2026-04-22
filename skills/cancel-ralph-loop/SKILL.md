---
name: cancel-ralph-loop
description: Cancel Ralph Loop in the active workspace. Use when the user asks to stop an active Ralph Loop run in this workspace.
---

# Cancel Ralph Loop

Use this skill from the workspace that already has an active Ralph Loop state.

Run:

```bash
bash scripts/run.sh
```

The wrapper calls the installed plugin runtime with `cancel`. If there is no active state in this workspace, report that directly instead of trying to bootstrap anything.
