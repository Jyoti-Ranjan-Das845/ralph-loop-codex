# Ralph Loop for Codex Desktop

Ralph Loop is a Codex desktop plugin that keeps the same task moving until it is actually done.

It gives Codex a Ralph-style continuation loop using:
- a Codex plugin for discovery and chatbox entry
- a global `Stop` hook in `~/.codex/hooks.json`
- a workspace state file in `.codex/ralph-loop/state.json`
- a completion promise like `<promise>DONE</promise>`

## What It Does

Normal Codex behavior is:
- you ask for work
- Codex does one pass
- Codex stops

Ralph Loop changes that behavior:
- you start the loop once
- Codex does a pass
- when Codex tries to stop, the `Stop` hook checks whether the task is complete
- if it is not complete, Ralph blocks the stop and sends the same task back
- the loop ends only when the completion promise is true, you cancel it, or the iteration cap is reached

## Supported Environment

This repo is built for:
- Codex desktop app
- macOS or Linux-style environments
- `python3` available on `PATH`
- `bash` available on `PATH`

This repo does **not** currently claim full Windows support.

## Quick Start

1. Clone this repo anywhere:

```bash
git clone <repo-url>
cd ralph-loop-codex
```

2. Install the plugin into your Codex home:

```bash
bash install-ralph-loop-home.sh
```

3. Restart Codex desktop.

4. Open **Plugins** in Codex, choose your personal/local plugin marketplace, search for `Ralph Loop`, and then install or refresh it.

5. Open a fresh thread in the workspace where you want the loop to run.

6. Use the strict entrypoint:

```text
$start-ralph-loop
```

## Recommended Thread Setup

If you want Ralph to work without permission interruptions:
- open the target workspace as a trusted project in Codex
- use a thread/configuration with full enough access for the task

If Codex keeps asking for permission in the middle of the job, the loop may still be active, but the approvals will interrupt autonomous progress.

## How To Start A Loop

Give Ralph Loop:
- the task prompt
- an exact completion promise
- a max iteration limit

Example:

```text
$start-ralph-loop

Start Ralph Loop here with:
- completion promise: TASK_DONE
- max iterations: 10
- prompt:

Work in the current workspace root.
Implement the requested task.
Only output <promise>TASK_DONE</promise> when the task is fully complete.
```

## How To Use It

Main skills:
- `$start-ralph-loop` starts the loop
- `$doctor-ralph-loop` checks whether the install and hook wiring are healthy
- `$cancel-ralph-loop` stops an active loop
- `$ralph-loop-help` explains the workflow

Preferred path:
- use `$start-ralph-loop` when you want deterministic startup

Convenience path:
- `@Ralph Loop`

## What Gets Installed

Home-level plugin files:
- `~/.codex/plugins/ralph-loop`
- `~/.agents/plugins/marketplace.json`
- `~/.codex/hooks.json`

Workspace-local runtime state:
- `.codex/ralph-loop/state.json`

The global `Stop` hook lives in `~/.codex/hooks.json`.  
The active task state lives in the workspace you are looping on.

## Update

When you pull a newer version of this repo:

```bash
bash install-ralph-loop-home.sh
```

Then:
1. restart Codex desktop
2. open **Plugins**
3. choose your personal/local plugin marketplace, search for `Ralph Loop`, and refresh or reinstall it

Codex runs installed plugin copies, not your cloned source directory directly.

## Uninstall

```bash
bash uninstall-ralph-loop-home.sh
```

Then restart Codex.

## Invalid Runs

Stop immediately and treat the run as invalid if Codex says:
- the plugin or skill is unavailable
- it is falling back to manual or direct execution
- it will do “pass 1 directly”
- it is editing plugin files instead of using the installed runtime

Those mean Ralph Loop is not actually running correctly in that thread.

## Verify The Install

Run:

```text
$doctor-ralph-loop
```

Healthy installs should show:
- Codex hooks enabled
- global stop hook present
- installed runtime present
- workspace state readable

## Development Notes

This repo is also a valid local plugin root:
- `.codex-plugin/plugin.json` is at the repo root
- `.agents/plugins/marketplace.json` points back to this repo for repo-local installation

That path is useful for development and inspection.  
For normal daily use, prefer the personal install flow.

## Testing

From the repo root:

```bash
python3 -m unittest discover -s tests -t . -v
```

## Extra Docs

- [Install Guide](docs/INSTALL.md)
- [Codex Parity Matrix](docs/CODEX_PARITY.md)
- [Ralph Anatomy](docs/RALPH_ANATOMY.md)
