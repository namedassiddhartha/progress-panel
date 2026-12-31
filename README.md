# Progress Panel

You have three videos and an app going with Claude, each in its own project. One is waiting for you to approve a script, another needs a cover, and the third has been stuck since yesterday on a question you never saw. To find out, you open every chat.

This panel puts all of it on one page: what needs your decision, what needs your review, what is moving, and what has stalled. You answer right there, and your answer goes back to the project it belongs to.

[中文说明](README.zh-CN.md) · Using Codex instead of Claude? See the [Codex version](codex/README.md) (early version).

![Demo: see what is waiting, ask for a shorter paragraph, pick a cover](docs/demo-en.gif)

The demo uses sample data and Claude’s replies are simulated. In real use you wait until Claude has finished, and how long that takes depends on the work. Sharper video to download: [English](docs/demo-en.mp4), [中文](docs/demo-zh.mp4).

## Who it’s for

People who work on several things with Claude at once and often have to make the call. It’s mainly meant for two groups.

**You make videos, posts or articles.** There is always a script to read, a title to choose or a cover to pick. Read the script in the panel and say “make the third paragraph shorter”. Only that paragraph changes, and you see what is different. Compare covers side by side, also at phone size, and click the one you want.

![Three covers side by side, with one recommended](docs/covers.png)

**You build your own product,** with or without knowing how to code. Claude asks where to store the data, whether the home screen is right, what to build next. Each question comes with the options, what each one means, and what Claude recommends. You pick one, and it carries on.

![A product decision with two options](docs/plan.png)

It also fits if you:

- do freelance work, with one project per client;
- have several research topics, papers or reports on the go;
- use Claude for a job hunt, a move or a trip.

If you only ask Claude a question now and then, you don’t need this.

## What it does

- **Shows what is waiting for you.** Decisions, reviews and things to do are kept apart, and you can answer many of them with one click.
- **Read and revise in the panel.** Full text on the left, a chat with that project’s Claude on the right. Say “shorten the second paragraph”, and the change is highlighted when it’s done. You can go back to any earlier version.
- **Look at images and pick covers.** See them side by side, and click a spot to say what should change there.
- **Nothing gets lost when work stops.** Items without updates move to Paused. Dropped items keep a record, and you can bring them back.
- **Mark anything done yourself.** One click in any group, with undo. That project’s Claude is told to stop, and moves the matching thread to done in Claude if nothing else in it is left to do.
- **Sync now.** One click asks every project to check its chats and write its latest progress. The panel shows who has answered and who hasn’t.
- **Every item links back to its own chat.**
- Works in dark mode and narrow windows, and can be installed as a desktop app.
- **In your language.** The panel is in English. If you use another language, Claude translates it while installing.

![Reading and chatting](docs/reader.png)

To look around first, download [`demo.html`](demo.html) and open it in your browser. It contains only sample data.

## What you need

- **Projects in Claude Code.** They are in public beta on Pro, Max, Ultra, Team and Enterprise plans, and are still being rolled out ([current details](https://code.claude.com/docs/en/claude-projects)). The classic projects in claude.ai chat are a different thing and won’t work here.
- Claude must be able to create artifacts that store data. If you aren’t sure, paste the prompt and Claude will tell you what is missing.
- No server, no API key, no coding.
- It uses some of your Claude usage: once for installing, then each time a project updates its progress or handles a comment. More projects use more.

## Install

1. Create a project in Claude Code: open [claude.ai/code](https://claude.ai/code) or the Code tab of the desktop app, select **Projects** in the sidebar (it may be under **More**), then **New project**. Call it “Apps”, for example.
2. Open [`PROMPT.md`](PROMPT.md), pick the short or the full prompt, and paste it in.
3. Claude goes step by step and stops when you need to click something:
   - Allow the permission prompt.
   - Save the skill card.
   - Open the panel, write anything on the right, and allow sending the first time. This confirms that your comments get through.
4. In every project you want to add, say “Connect to the progress panel”. Or press “Add a project” under the project list in the panel, copy the prompt it shows, and send that. It also works where the skill isn’t available.
5. Optional, as a Mac app: open the panel in the Claude desktop app on a Mac, click “···” next to its title, choose Install as app.

So it takes one prompt and a few clicks. Claude can’t make those clicks for you.

If Claude can’t reach GitHub, press Code → Download ZIP on this page and send it the file.

## Languages

The prompt is in English for everyone. Claude works out which language you normally use. If it’s English, it installs right away. If it’s another one, it asks which you want.

All interface texts are in one file. [`lang/en.json`](lang/en.json) is the base and [`lang/zh-CN.json`](lang/zh-CN.json) is a finished Chinese version. The build stops if a text is missing or a placeholder is broken. To change the language later, just tell Claude.

## Where your data is

The panel is created in your own Claude account, and by default only you can open it. The page sends nothing to other websites. Progress, texts and comments of all projects are stored in the panel’s own database.

**Chats in the desktop app.** Chat links open in your browser. If you install the panel as a desktop app and want them to open in the Claude desktop app instead, ask Claude to turn on “desktop chats and local files”. This needs the full access described below. Only the installed app can do this. When you click a chat in a panel you opened inside Claude or in a browser, that panel asks the installed app on your computer to open it. If the app doesn’t answer, you get a web link instead.

**Files on your computer.** The panel as it comes can’t open them, and asks for no access to your computer. It shows a file’s name and lets you copy its path. If you install the panel as a desktop app and want it to open files and preview images from your computer, ask Claude to turn on the same option. The app then asks for full access when you first open a chat or a file or show previews. That permission covers running programs and changing files, although this page only reads image files for previews, opens files, shows them in their folder and opens Claude chat links. If you say no, chats open in the browser and everything else keeps working. Claude Desktop asks again after the panel is updated.

Don’t share your installed panel. Anyone who can open it can read everything in it, from every project.

## Known limits

- **Projects don’t always connect by themselves.** With the skill installed, Claude may connect a new project when it starts working there, or it may not. If it doesn’t, say “Connect to the progress panel”.
- **Each project turns on its own alerts.** If one hasn’t, your comments are saved but nobody answers, and the panel tells you so.
- **Each project’s Claude writes its own progress.** If it forgets, the panel is out of date. Press Sync now. If a project doesn’t answer, say “Update the panel” there. Each sync wakes every project’s Claude, so it uses some of your Claude usage.
- **In the installed desktop app,** sending comments hasn’t been fully tested. If it doesn’t work, open the panel in your browser or in Claude.
- It relies on Claude’s artifact features, which may change.

## Files

| File | Purpose |
|---|---|
| `PROMPT.md` | The prompt to paste |
| `INSTALL.md` | Installation steps, written for Claude |
| `index.html` | The panel, empty and ready to use |
| `demo.html` | Demo with sample data |
| `rules.md` | How projects register, update and handle comments |
| `skill/SKILL.md` | The connecting skill |
| `lang/` | Interface texts, one file per language |
| `capabilities.json` | The artifact features the panel uses |
| `src/` | Page source. Run `python3 src/build.py` after changes |

## About

This is not an official Anthropic product. MIT licensed: use it, change it, share it. The icons are drawn for this project, and the fonts are the ones on your computer.
