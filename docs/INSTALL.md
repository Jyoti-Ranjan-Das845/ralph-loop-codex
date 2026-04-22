# Install Ralph Loop in Codex Desktop

## Personal Install

This is the recommended path.

1. Clone the repo:

```bash
git clone <repo-url>
cd ralph-loop-codex
```

2. Run the installer:

```bash
bash install-ralph-loop-home.sh
```

3. Restart Codex desktop.

4. Open **Plugins** in Codex.

5. Install or refresh `Ralph Loop`.

6. Open a fresh thread in the workspace where you want to run the loop.

7. Start with:

```text
$start-ralph-loop
```

## What The Installer Changes

It updates:
- `~/.codex/plugins/ralph-loop`
- `~/.agents/plugins/marketplace.json`
- `~/.codex/hooks.json`
- `~/.codex/config.toml`

Specifically:
- it installs the plugin in your Codex home
- it merges the marketplace entry
- it merges the global Ralph `Stop` hook
- it ensures `codex_hooks = true`

## Repo-Local Install

This repo also includes:
- `.codex-plugin/plugin.json`
- `.agents/plugins/marketplace.json`

So if you open this repo itself in Codex, you can install it as a repo-local plugin for development.

That path is useful for inspection and plugin work.  
For normal use across projects, prefer the personal install.

## Recommended Thread Settings

For autonomous looping:
- use a trusted workspace
- use enough permissions for the task
- avoid approval-heavy thread settings when possible

If Codex asks for permission every step, the loop can still be active, but approvals will interrupt progress.

## Starting The Loop

Minimum inputs:
- task prompt
- completion promise
- max iterations

Example:

```text
$start-ralph-loop

Start Ralph Loop here with:
- completion promise: DONE
- max iterations: 10
- prompt:

Work in the current workspace root.
Do the requested task.
Only output <promise>DONE</promise> when it is fully complete.
```

## Updating

When the repo changes:

```bash
bash install-ralph-loop-home.sh
```

Then:
1. restart Codex
2. open **Plugins**
3. refresh or reinstall `Ralph Loop`

Codex uses installed plugin copies, so reinstalling the home plugin alone is not enough without the app refresh/restart step.

## Uninstall

```bash
bash uninstall-ralph-loop-home.sh
```

Then restart Codex.

## Invalid Runs

Treat the run as invalid if Codex says any of these:
- plugin unavailable
- skill not callable
- falling back to manual execution
- doing the first pass directly

That means Ralph Loop is not actually running in that thread.

## Troubleshooting

Use:

```text
$doctor-ralph-loop
```

Use:

```text
$cancel-ralph-loop
```

if you need to stop an active loop.

