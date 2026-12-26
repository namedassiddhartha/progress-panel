"""Build index.html from the files in src/.

  python3 src/build.py                    English
  python3 src/build.py lang/zh-CN.json    another language, using that word file
  python3 src/build.py --words            rewrite lang/en.json, the list of everything to translate

Add --local-files to let the installed desktop app open and preview files on
this computer. It then asks for full access to the computer, so it is off by
default. INSTALL.md explains it.

A word file maps each English text to its translation. The build stops and says
what is wrong if a text is missing or a {placeholder} was changed.
"""
import json
import re
import sys
from html import escape
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent
TITLE = "Progress Panel"
META = {
    "@lang": "en",
    "@language": "English",
    "@title": TITLE,
    "@connect": "Connect to the progress panel",
    "@update": "Update the panel",
    "@feedback": "Handle panel feedback",
    "@skill": "Connects the current project to the user’s progress panel and keeps it up to date. Use when the user says “Connect to the progress panel”, “Update the panel” or “Handle panel feedback”, or when work starts in a project that isn’t registered in the panel yet. Not for one-off chats outside a project.",
}


def read(name):
    return (here / name).read_text(encoding="utf-8")


def texts(js):
    """Every text the page can show: the first argument of each tr() call."""
    return list(dict.fromkeys(json.loads(m) for m in re.findall(r'\btr\(("(?:[^"\\]|\\.)*")', js)))


def slots(text):
    """Names used in {placeholders}; a repeated one counts once."""
    return set(re.findall(r"\{(\w+)", text))


def check(words, js):
    wanted, problems = texts(js), []
    for key in META:
        if not str(words.get(key, "")).strip():
            problems.append(f"missing setting: {key}")
    for key in ("@connect", "@update", "@feedback"):
        if str(words.get(key, "")) not in str(words.get("@skill", "")):
            problems.append(f"@skill must contain the phrase in {key}")
    for key in wanted:
        value = words.get(key)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"not translated: {key}")
            continue
        if slots(key) != slots(value):
            problems.append(f"placeholders differ: {key}  ->  {value}")
        rest = re.sub(r"\{\w+(\|[^|{}]*)*\}", "", value)
        if "{" in rest or "}" in rest:
            problems.append(f"broken placeholder: {key}  ->  {value}")
        if "##" in value:
            problems.append(f"remove the ## note: {key}  ->  {value}")
    for key in words:
        if key not in META and key not in wanted:
            problems.append(f"unknown text (was the English key changed?): {key}")
    letters = lambda k: len(re.sub(r"\{[^{}]*\}|[^A-Za-z]", "", k))
    same = [k for k in wanted if letters(k) > 12 and words.get(k) == k]
    if same and words.get("@lang", "").split("-")[0] != "en":
        problems += [f"still in English: {k}" for k in same]
    return problems


js = read("app.js")
args = sys.argv[1:]
manifest = ""
if "--local-files" in args:
    args.remove("--local-files")
    manifest = '<script type="application/json" id="claude-artifacts-manifest">{"permissions": ["full-access"]}</script>\n'
arg = args[0] if args else ""
if arg == "--words":
    out = {**META, **{k: k.split("##")[0] for k in sorted(texts(js))}}
    (root / "lang" / "en.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"lang/en.json: {len(out) - len(META)} texts")
    sys.exit()
table = dict(META)
if arg:
    table = json.loads(Path(arg).read_text(encoding="utf-8"))
    problems = check(table, js)
    if problems:
        sys.exit("\n".join([f"{len(problems)} problems in {arg}, nothing was built:", *problems]))
tongue, title = escape(table["@lang"]), table["@title"]
own = {k: v for k, v in table.items() if k not in META} if arg else {}
words = '<script type="application/json" id="words">' + json.dumps(own, ensure_ascii=False).replace("<", "\\u003c") + "</script>\n"
css = read("base.css") + read("cards.css")
html='''<!DOCTYPE html>
<html lang="'''+tongue+'''"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>'''+escape(title)+'''</title>
<meta name="claude:search" content="One progress panel for several projects. An overview shows everything waiting for the person, as white cards, with a thin coloured edge on the few that need a decision; each project has its own page with steps, groups and a short list of finished work. Opening an entry shows its full text and local files; a comment on a paragraph goes back to the project the entry belongs to. Also: status board, tracker, review inbox, to-do list.">
'''+manifest+'''<style>'''+css+'''</style></head><body data-layout="page">
<button type="button" id="menu" aria-expanded="false" aria-controls="nav"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 5.5h14M3 10h14M3 14.5h14"/></svg>Projects</button><div id="scrim"></div><nav id="nav" aria-label="Choose a project"><button id="navall" class="n" type="button">Overview</button><button id="navdone" class="n" type="button">Done</button><h2 id="ph" hidden>Project</h2><ul></ul><div id="sect"></div><button id="get" class="n" type="button" hidden aria-label="Install as a Mac app"></button><p id="foot" role="status">Loading…</p></nav>
<main id="list" tabindex="-1"></main><div id="tools"><span id="look" role="group" aria-label="View as"><button type="button" value="cards" title="Cards" aria-label="Cards"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3.3 4h6a1 1 0 0 1 1 1v3a1 1 0 0 1-1 1h-6a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zM5 11.5h4.3a1 1 0 0 1 1 1V15a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1v-2.5a1 1 0 0 1 1-1zM13.7 5h3a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1h-3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z"/></svg></button><button type="button" value="list" title="List" aria-label="List"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 5.8h14M3 10h14M3 14.2h14"/></svg></button></span><button type="button" id="sort"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M6.5 4v12M3.5 7l3-3l3 3M13.5 16V4M10.5 13l3 3l3-3"/></svg></button><span id="hunt"><input id="find" type="search" placeholder="Find something" aria-label="Find something"><button type="button" id="seek" aria-label="Search"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M8.8 3.5a5.3 5.3 0 1 1 0 10.6a5.3 5.3 0 0 1 0-10.6zM12.7 12.7L16.8 16.8"/></svg></button></span></div>
<section id="det" aria-label="Details"></section><p id="toast" role="status"></p>
'''+words+'''<script>{
'''+js+'''
}</script></body></html>
'''
(root / "index.html").write_text(html, encoding="utf-8")
print(f"index.html: {tongue}, {len(own) or len(texts(js))} texts")
