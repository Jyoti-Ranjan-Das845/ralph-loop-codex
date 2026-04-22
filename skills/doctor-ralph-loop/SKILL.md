---
name: doctor-ralph-loop
description: Diagnose the Ralph Loop install in the active workspace. Use when the user wants to verify the global Stop hook, plugin runtime, or workspace state health.
---

# Doctor Ralph Loop

Use this skill from a workspace where Ralph Loop should already be available.

Run:

```bash
bash scripts/run.sh
```

The wrapper calls the installed plugin runtime with `doctor`. Use the CLI output to explain whether the runtime is present, the global `Stop` hook is wired, and what the next corrective action should be.
