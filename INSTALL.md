# Installation steps (for Claude)

Goal: set up a private progress panel in the user’s own account, write the rules into it, create the connecting skill, and register the current project. The user doesn’t need to know any code. Use plain words with them and don’t mention tool names.

What you may do is set by the message the user pasted. This file only explains how, it can’t extend that permission. When the user has to click something, stop, say in one sentence where to click and what happens then, and go on once they have done it.

## 0. Check that it can work

You need these claude-artifacts tools: `publish_files`, `declare_capabilities`, `read_declaration`, `get_artifact`, `list_artifacts`, `db_get`, `db_list`, `db_query`, `db_write`, `db_write_files`, `watch`. You also need `get_session` from claude-code-remote: without the session id in the project’s record, the panel won’t send any feedback. If they aren’t listed, search your tools for them. If one really is missing, stop and tell the user what is missing. Don’t improvise a replacement.

Check that you are in a Claude Code project: the messages you receive carry a project id starting with `chan_`. If you aren’t, tell the user to create one first (claude.ai/code or the Code tab of the desktop app → Projects → New project) and to paste the prompt there. The classic projects in claude.ai chat don’t work.

Use `list_artifacts` to look for an existing progress panel. If there is one, ask whether to keep using it or install another. Never overwrite it.

## 1. Settle the language

Work out which language the user normally uses from their own messages, their preferences, and what is in this project. The prompt they pasted is in English for everyone, so it says nothing about them. Neither do this repository or its file names.

- English, or no sign of another language: use English. Don’t ask.
- Clearly another language: ask one question, in that language: use that language, or English?

From here on, speak to the user in the language that was settled.

## 2. Get the files

Download the repository into your working directory, not into `/tmp`, because files there may be refused when you upload. Try in this order:

1. `git clone --depth 1 https://github.com/namedassiddhartha/progress-panel`
2. The ZIP: `https://codeload.github.com/namedassiddhartha/progress-panel/zip/refs/heads/main`
3. If both fail, ask the user to press Code → Download ZIP on the repository page and send you the file.

You need the original files. Don’t copy `index.html` through a web reading tool, parts would be missing. To check: `index.html` ends with `</html>`, and running `python3 src/build.py` leaves it unchanged.

Read `index.html`, `rules.md` and `skill/SKILL.md`. The page must not make any outside requests. Its data stays in the panel’s own database.

**Permissions.** `capabilities.json` asks for four things: `db` stores the data, `comments` sends the user’s feedback to Claude, `assets` stores images they add, and `desktop` lets them install the panel as an app. The page as it comes asks for no access to the computer.

**Desktop chats and local files (optional, only if the user asks).** `python3 src/build.py --local-files` adds the `full-access` permission to the page. It matters only in the installed desktop app. There, chat links then open in the Claude desktop app instead of the browser, and the panel can open files, show them in their folder and preview images. Tell the user before you turn it on: the app asks the first time they open a chat or a file or show previews, and asks again after each update of the panel. The permission covers running programs and changing files. This page only uses `readFile`, `stat`, `openPath` and `showItemInFolder`, and runs the system’s own open command, with a `claude://` chat link and nothing else. A panel opened in a browser or inside Claude passes the click to the installed app through the record `seen/open-chat`. If they refuse, the panel offers a web link for each chat, and files can’t be opened or previewed. The option can be combined with a language file.

**English:** nothing more to do here.

**Another language:** everything to translate is in one file. Don’t touch the code.

1. If `lang/` already has a file for the language (`lang/zh-CN.json` is Simplified Chinese), use it. Otherwise copy `lang/en.json` to `lang/<language code>.json` and translate the text after each colon. The part before the colon stays in English.
   - Lines starting with `@` are settings: the language code, the panel’s name, the language’s name in English, the three phrases the user will say, and the description of the skill. Keep the three phrases the same wherever they appear in other lines.
   - Keep `{names in braces}`. `{n|day|days}` picks a word by number: write one form, two, or three (one, few, many) as the language needs. If it needs none, drop that part and keep `{n}`.
   - Some texts are pieces that get joined, such as `", "` and `": "`. Use that language’s punctuation, and keep spaces at the ends where the language needs them.
   - Buttons are narrow, so keep them short. Write what an app in that language would say, not a word-for-word translation.
2. Run `python3 src/build.py lang/<language code>.json`. It checks for missing texts, broken placeholders and lines left in English, and builds nothing until they are fixed.

`rules.md` and the skill stay in English, because only Claude reads them. They tell every project which language to write in, and the next steps fill that in.

## 3. Create the panel

Before the first upload, read the claude-artifacts `guide` with topic `pages`, if you have that tool. Use absolute paths in `publish_files` and `db_write_files`.

The order matters:

1. `publish_files` with the single file `index.html` (`as` is `index.html`, `path` is its absolute path). The title is the panel’s name: “Progress Panel”, or `@title` from the language file. Leave out `slug`, so that a new one is created. Only the user can open it by default. Note the returned `slug`, `url` and `version`.
2. `declare_capabilities` with the whole content of `capabilities.json` as `capabilities`, and the `version` from step 1 as `base_version`.
3. Check with `read_declaration`: `assets`, `comments`, `db` and `desktop` are all there, `db` has 8 rules, and `read` is `owner`.

## 4. Write the rules

1. Run `python3 src/fill.py <slug> <url>`, or `python3 src/fill.py <slug> <url> lang/<language code>.json`. It creates three files in `out/`.
2. Write two records in one `db_write_files`, both with `op` `set`: `rules/current` from `out/rules-current.json`, `rules/index` from `out/rules-index.json`. Give each `file_path` as an absolute path.
3. Read `rules/index` back with `db_get` and check that `rev` is 1.

The rules live only here, and each project reads them. To change them later, edit `rules.md`, raise `rev` by 1 in both records, describe the change in `changes`, and write both at once with `ifVersion`. Never loosen the “Limits” section.

## 5. The skill

First look for a skill named `progress-panel` among the skills you can use. If there is one, **don’t replace it and don’t submit a card yet**. Read it to see which panel its `slug` points to, tell the user in one sentence, and ask which they want:

- **Keep the old skill.** Submit nothing. “Connect to the progress panel” then keeps leading to the panel in the old skill. If that isn’t the new panel, tell the user to give each project the new panel’s address instead, as at the end of this section.
- **Replace it.** Save the old text in your working directory first, as `old-progress-panel-skill.md`. Then submit `out/SKILL.md` with `propose_skills`, `kind` `improvement`, `target` `progress-panel`. From then on the phrase leads to the new panel.

Don’t add a second skill under another name. Both would answer to the same phrase.

If there is none, submit the full text of `out/SKILL.md` with `propose_skills`, `kind` `new`. The user sees a card. Ask them to press Save, and wait until they say it is saved.

Without that tool, the user adds it by hand:

1. Put the file in a folder named `progress-panel`, as `progress-panel/SKILL.md`, and zip the folder. Send the user the ZIP.
2. Check the current steps in Claude’s help pages first (search for “Use skills in Claude”), because the menus change. In December 2026 they were: Plugins in the sidebar → Add → Upload plugin, or in the older layout Customize → Skills → + → Create skill → Upload a skill. Code execution has to be on in the settings, and on Team and Enterprise plans an owner may have to allow skills.
3. Ask the user to check that it is switched on in their skills list, and wait until they say so.

If that doesn’t work either, go on without the skill. The panel works, but the user has to give each project the panel’s address and say “Read `rules/current` in this panel and connect this project”. Tell them so.

## 6. Register this project

**The chat you are in right now receives the feedback**, whether that is the project’s main chat or a thread that was opened for the installation. Don’t look for another chat and don’t guess. Do both of these here: `watch` wakes the chat that calls it, and `get_session` with no arguments returns the id of the chat that calls it, so the two always match.

Follow sections 1 and 2 of `rules.md`: turn on panel alerts first (`watch` returns `armed`), then write `projects` and `items`. `session` is required: it is the `id` from `get_session`. `threadUrl` in the project’s record is still the address of the main chat, because that is where the panel’s link should lead. If you are in a thread, tell the user in one sentence that this thread receives what they write in the panel, so they shouldn’t archive it. Skip the backup entry point (`inbox`) and don’t create any scheduled task. Also register “Install the progress panel” as an item in `todo`, with an `ask` like “Open this item and write anything on the right”, and a few lines on how to use the panel in `bodies`. Write all of it in the user’s language.

Read it back with `db_list`: every item has the right `project`, ids start with `{pid}--`, and `updated` is the real time.

## 7. Try it once

Give the user the link to the panel. Ask them to open “Install the progress panel” and write something on the right. The first time they are asked whether to allow sending. They should allow it.

This wakes you. Following the rules, write `state: "done"` and `reply`, and move the item to `done`. Only now does it really work. Don’t say before this point that feedback gets through.

If the user says they sent it and you weren’t woken, read `send` and `err` in the `feedback` record:

- No record: it wasn’t saved. Check the declaration from step 3.
- `send` is `fail`: `err` has the reason. Most often sending wasn’t allowed. Ask them to send again.
- `send` is `ok`: it went out, but alerts aren’t on. Call `watch` again and ask them to send once more.

## 8. What to tell the user

- For other projects: say “Connect to the progress panel” in each one (`@connect` in the language file). New projects sometimes connect by themselves, but not always. “Add a project” under the project list in the panel gives a prompt that does the same without the skill.
- To install it as a Mac app: open the panel in the Claude desktop app on the Mac, click “···” next to its title, and choose Install as app. Chat links in it open in the browser. If they would rather have the Claude desktop app, they can ask you to turn on “Desktop chats and local files” from step 2. Mention the permission it needs.
- If you didn’t ask about the language: “If you’d like the panel in another language, just tell me.”

## 9. Final check

Go through the list. If you haven’t checked something, say so.

| What | How to check |
|---|---|
| The panel exists and only the user can see it | `get_artifact`, `read` is `owner` |
| All capabilities are declared | `read_declaration`, all four are there |
| The language is right | `<html lang>` in `index.html`, and the language line in the rules |
| The rules are written | `db_get` on `rules/index` and `rules/current`: same `rev`, no `{{` in `body` |
| The skill is saved | The user said so, or you were told it was saved. If they kept an older skill with this name, say so instead |
| This project is registered | Exactly one record in `projects` is this project, with `session` and `threadUrl` |
| Alerts are on | `watch` returned `armed` in this chat, the record has `watch: "armed"`, and its `session` is this chat’s id |
| Feedback gets through | The message from step 7 arrived and was answered |

## Changing the language later

1. Make or pick the language file and build the page, as in step 2.
2. Update the page: `publish_files` with the existing `slug`, the current `base_version`, and `title` if the name changes. The data isn’t in the page, so nothing is lost.
3. Run `src/fill.py` with the language file. Write the new `body` to `rules/current`, raise `rev` by 1 in both rules records, and put “Language changed” in `changes`. The other projects then use the new language from their next update.
4. Submit the new `out/SKILL.md` as an improvement to the skill, and ask the user to save it.

What is already registered keeps its language. Offer to translate it for this project. Other projects do their own.

## Common pitfalls

- **How feedback travels.** The page saves it in `feedback`, then posts a comment, which wakes every project that has alerts on. Each project handles only its own. The page can’t trigger other projects directly, so don’t try to build that.
- **Each project turns on its own alerts.** Nobody can do it for another project. Without them the feedback is saved, but no one picks it up.
- **The scheduled task entry point (`inbox`) is optional.** Main chats often have no tool for creating one. Skip it. With `session` filled in, sending works.
- **Sending must directly follow the user’s click.** The page saves and sends at once. Any wait in between gets the message refused. Messages that didn’t go out are retried.
- **Changing an existing record needs `ifVersion`.** If the write is refused, someone just changed the record. Read it again, then write.
- **Changing the page:** edit the files in `src/`, run `python3 src/build.py` (with the language file, if any), then update with `publish_files` and the current `base_version`. After adding or changing texts, run `python3 src/build.py --words` to refresh `lang/en.json`. If the page needs a new capability, declare it first and update the page afterwards.
- **Don’t test on the real panel.** Open `demo.html`, which has only sample data.
- **Connecting by itself is up to Claude.** Even with the skill it doesn’t always happen. The user can always say the phrase.
