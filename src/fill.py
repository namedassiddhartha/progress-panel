"""Put the panel's id, address and language into the rules and the skill.

  python3 src/fill.py <slug> <panel URL>                       English
  python3 src/fill.py <slug> <panel URL> lang/zh-CN.json       another language

Writes three files to out/.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

if len(sys.argv) not in (3, 4) or not sys.argv[2].startswith("https://"):
    sys.exit(__doc__)
slug, url = sys.argv[1:3]
root = Path(__file__).resolve().parent.parent
out = root / "out"
out.mkdir(exist_ok=True)
source = Path(sys.argv[3]) if len(sys.argv) == 4 else root / "lang" / "en.json"
words = json.loads(source.read_text(encoding="utf-8"))
values = {"PANEL_SLUG": slug, "PANEL_URL": url}
for name in ("language", "title", "connect", "update", "feedback", "skill"):
    values[name.upper()] = words["@" + name]


def fill(path):
    text = (root / path).read_text(encoding="utf-8")
    for name, value in values.items():
        text = text.replace("{{" + name + "}}", value)
    if "{{" in text:
        sys.exit(f"{path} still has an empty placeholder")
    return text


index = {
    "rev": 1,
    "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "changes": "First version.",
}
for name, data in (
    ("rules-index.json", index),
    ("rules-current.json", {**index, "body": fill("rules.md")}),
):
    (out / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
(out / "SKILL.md").write_text(fill("skill/SKILL.md"), encoding="utf-8")
print("out/:", *(p.name for p in sorted(out.iterdir())))
