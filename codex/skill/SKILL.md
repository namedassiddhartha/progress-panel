---
name: progress-panel
description: Open, check or stop the user's progress panel for Codex, a local page that shows all Codex tasks and which ones wait for the user. Use when the user says "open the progress panel", "stop the progress panel", "打开进度面板", "关掉进度面板", or that the panel doesn't work.
---

<!-- codex-progress-panel-skill -->

# Progress panel

A page on this computer that lists all Codex tasks: which wait for the user, which are done, which are running, which have stopped. It reads the tasks by itself. You never need to write anything into it.

Answer in the language the user writes in.

## Open

Run this outside the sandbox, because it starts a small local server that has to keep running and starts Codex's own `app-server` to read the task list. Ask for approval the usual way.

```
{{RUN}} open
```

It prints an address that starts with `http://127.0.0.1:`. Open it in the in-app browser if you can. If you can't, run the same command with `--browser` at the end, which opens the normal browser. The address contains a private key, so give it only to the user and don't save it in files.

## Stop

```
{{RUN}} stop
```

## When something is wrong

```
{{RUN}} check
```

It prints versions and counts, no task contents. Tell the user in one or two sentences what is wrong. Don't change the panel's files, Codex's settings or anything in `~/.codex` to fix it.
