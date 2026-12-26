# Progress panel for Codex

All your Codex tasks on one page: which are waiting for you, which are finished, which are still running and which have stopped. One click opens the task in the Codex desktop app, so you don’t have to scroll through chats or ask how things are going.

[中文说明](README.zh-CN.md)

![Overview with sample tasks](docs/overview-en.png)

> **Early version.** Tested on Linux with the real Codex program (0.180.0), a stand-in for the model and made-up tasks. **Not yet tested with the Codex desktop app on a Mac or on Windows**, including the button that opens a task there. If something doesn’t work, please open an issue.

## What it does

- **Shows what is waiting for you.** Codex asked a question, wants you to pick an option, or is probably waiting for your approval.
- **Shows how far each task is.** Finished, running, stopped or failed, with the last message, and the steps if Codex made a plan.
- **Finds the task again.** Tasks are grouped by project. “Open in Codex” goes straight to the right one.
- **Read the conversation in the panel,** including which options Codex offers.
- **Tidy up.** Mark a task as handled or for later. It comes back when something new happens in it.
- You don’t have to connect anything. Tasks you already have show up by themselves.
- English and Chinese, dark mode, narrow windows.

![Reading a task](docs/task-en.png)

## Install

Copy the prompt in [`PROMPT.md`](PROMPT.md) into a new task in the Codex desktop app. Codex does the rest and asks you for a few approvals.

You need the Codex desktop app and Python 3.9 or newer. No server, no API key. The panel itself uses none of your Codex allowance. Only the installation and saying “open the progress panel” do.

Afterwards say **“open the progress panel”** in any task. On a Mac you can also double-click `Open progress panel.command` in the folder `.codex-progress-panel` in your home folder, which doesn’t need Codex at all.

To look around first, run `python3 codex/panel.py demo` and open the address it prints. All tasks in it are made up.

## What it can’t do

- **It can’t reply for you.** Codex lets only one program write to a task at a time, and refuses the panel while the desktop app has the task open. So the panel copies your reply and opens the task, and you paste it there. Approvals and choices are also made in Codex.
- **“Waiting for your approval” is a good guess, not a fact.** Codex doesn’t tell other programs about it. The panel sees a command that needs your approval and has no result yet. An approved command that is still running looks the same. Other kinds of approval, such as for tools and file changes, may show as “Working”.
- **“It asked you something” is a guess too.** It means that the last message ends with a question.
- **If Codex crashes in the middle of a task,** the task shows as “Working” until 30 minutes have passed without activity.
- Tasks without activity for 14 days are listed under “Earlier”, without details. Only tasks stored on this computer show up, no cloud tasks.
- Updating takes a few seconds, and only happens while the page is visible.
- Part of this relies on Codex’s session files and on an interface that Codex calls experimental. An update of Codex can break it.

## Your data and permissions

Everything stays on your computer. The page is served on `127.0.0.1`, which other computers can’t reach, and it only opens with a private key that is created during installation.

**It reads**
- your task list and the texts in your tasks, by asking Codex’s own `codex app-server`;
- the end of the matching files in `~/.codex/sessions`, to see what a running task is waiting for.

**It writes** only to `~/.codex-progress-panel` (the program, the key, your marks, a log) and its skill in `~/.agents/skills/progress-panel`.

**It doesn’t**
- ask for an account or password, or open Codex’s login file `auth.json`. The `app-server` is part of Codex and handles the login itself, as it always does;
- send anything to the internet. The `app-server` it starts is pointed at a dead address, so it doesn’t get out either;
- send messages, answer approvals, or change or delete tasks. The code only allows three kinds of request, and all of them read.

Codex’s `app-server` keeps its own housekeeping files in `~/.codex` up to date while it runs, as it does for any program that uses it. It is closed two minutes after you stop looking at the panel.

Codex has to run the panel outside its sandbox, because the panel keeps running after the task ends. That is why it asks for your approval.

## Stop and remove

Say “stop the progress panel”. To remove it completely, including the skill, run:

```
python3 ~/.codex-progress-panel/app/panel.py uninstall
```

Your Codex tasks are not touched.

## Files

| File | What it is |
|---|---|
| `panel.py` | The whole program: reads the tasks and serves the page |
| `index.html` | The page |
| `skill/SKILL.md` | Lets you say “open the progress panel” |
| `demo.json` | Made-up tasks for the demo |

This is not an official OpenAI product. “Codex” and “ChatGPT” belong to OpenAI. MIT licensed, like the rest of this repository.
