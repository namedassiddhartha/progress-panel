# Prompt

Paste this into a new task in the Codex desktop app. It is in English for everyone. Codex answers in the language you normally use, and the panel follows the language of your browser.

```text
Set up the progress panel from https://github.com/namedassiddhartha/progress-panel on this computer. Only the folder codex/ is meant for you, the rest is for another app.

1. Download the repository into a temporary folder. Read codex/README.md, codex/panel.py, codex/index.html and codex/skill/SKILL.md before you run anything. Make sure the panel only runs on this computer, sends nothing anywhere, and never opens my login file. If anything looks odd, stop and tell me.
2. Find Python 3.9 or newer on this computer. If there is none, stop and tell me. Don’t install it without asking.
3. Run: python3 codex/panel.py install
4. Run: python3 ~/.codex-progress-panel/app/panel.py check
   This has to run outside the sandbox, so ask me for approval. It prints versions and counts, no contents of my tasks. If it fails, tell me what it printed and don’t improvise.
5. Run: python3 ~/.codex-progress-panel/app/panel.py open
   Also outside the sandbox. Open the address it prints in the in-app browser. If that isn’t possible, run it again with --browser at the end.
6. Ask me to click “Open in Codex” on any task, and to tell you whether the right task opened.
7. Tell me in a few sentences what works and what doesn’t. Don’t say something works if neither of us checked it. Tell me that from now on I can say “open the progress panel”.

Don’t change my Codex settings, don’t change or delete anything in ~/.codex, and don’t replace a skill I already have. Ask me before anything that costs money. I don’t know how to code, so tell me in one sentence where to click when you need me. Talk to me in the language I normally use.
```

Later, in any task:

```text
Open the progress panel
```
