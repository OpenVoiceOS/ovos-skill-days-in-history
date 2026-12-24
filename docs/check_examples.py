#!/usr/bin/env python3
"""Compare the tables and sentences of README.md and docs/ with the source.

Reads __init__.py, pyproject.toml, locale/ and test/ as files. Imports the
standard library only. Exits 1 on a difference.
"""
import ast
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCALE = ROOT / "locale"
LEADERS = ["pt-PT", "pt-BR", "es-CO", "fr-FR", "it-IT", "de-DE", "nl-NL", "da-DK",
           "kab", "hi-IN", "bn-IN", "mwr"]
SKILL = "ovos-skill-days-in-history.openvoiceos"
INTENTS = ("today_in_history", "births_in_history", "deaths_in_history",
           "year_in_history", "tell_me_more_intent")

errors = []
checked = {}


def check(group, ok, message):
    checked[group] = checked.get(group, 0) + 1
    if not ok:
        errors.append(f"{group}: {message}")


def page(name):
    return (ROOT / name).read_text(encoding="utf-8")


def tables(text):
    """[(header cells, [row cells])] of every markdown table of a page."""
    found, block = [], []
    for line in text.splitlines() + [""]:
        if line.startswith("|"):
            cells = re.split(r"(?<!\\)\|", line.strip()[1:-1])
            block.append([cell.strip() for cell in cells])
        elif block:
            found.append((block[0], block[2:]))
            block = []
    return found


def table(name, header):
    for head, rows in tables(page(name)):
        if head[:len(header)] == header:
            return rows
    check("tables", False, f"{name}: no table {header}")
    return []


def lines(path):
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")]


def expansions(template):
    """Every sentence of a template with (a|b), [a] and {slot}."""
    match = re.search(r"\(([^()\[\]]*)\)|\[([^()\[\]]*)\]", template)
    if not match:
        yield " ".join(template.split())
        return
    options = match[1].split("|") if match[1] is not None else match[2].split("|") + [""]
    for option in options:
        yield from expansions(template[:match.start()] + option + template[match.end():])


def matches(sentence, lang, intent):
    for template in lines(LOCALE / lang / f"{intent}.intent"):
        for expanded in expansions(template):
            parts = re.split(r"(\{[^}]*\})", expanded)
            pattern = "".join(".+" if p.startswith("{") else re.escape(p) for p in parts)
            if re.fullmatch(pattern, sentence, re.IGNORECASE):
                return True
    return False


def quoted(cell):
    return re.findall(r'"([^"]+)"', cell)


def dialog(lang, name):
    return [line.rstrip(".") for line in lines(LOCALE / lang / f"{name}.dialog")]


def has(lang, name):
    return (LOCALE / lang / name).is_file()


# intents: the decorators of the skill and the intent table
tree = ast.parse(page("__init__.py"))
decorated = {call.args[0].value.removesuffix(".intent")
             for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
             for call in node.decorator_list
             if isinstance(call, ast.Call) and getattr(call.func, "id", "") == "intent_handler"}
check("intents", decorated == set(INTENTS), f"code registers {sorted(decorated)}")
rows = table("docs/voice-commands.md", ["Intent"])
documented = [row[0].strip("`").removesuffix(".intent") for row in rows]
check("intents", set(documented) == decorated and len(documented) == len(decorated),
      f"table lists {documented}")
for row, intent in zip(rows, documented):
    if intent not in decorated:
        continue
    sentence = quoted(row[2])[0]
    check("sentences", matches(sentence, "en-US", intent), f"{sentence!r} not in en-US {intent}")

# README "What to say"
for row in table("README.md", ["You say"]):
    sentence = quoted(row[0])[0]
    check("sentences", any(matches(sentence, "en-US", i) for i in INTENTS),
          f"{sentence!r} is in no en-US intent file")

# sentences in other languages
readme = page("README.md")
for sentence, lang in re.findall(r'"([^"]+)" \(([a-z]{2}-[A-Z]{2}|kab)\)', readme):
    check("sentences", any(matches(sentence, lang, i) for i in INTENTS),
          f"{sentence!r} is in no {lang} intent file")
leader_rows = table("docs/voice-commands.md", ["Language", "You can say"])
for lang, cell in leader_rows:
    sentence = quoted(cell)[0]
    check("sentences", any(matches(sentence, lang, i) for i in INTENTS),
          f"{sentence!r} is in no {lang} intent file")
shipped = sorted(p.name for p in LOCALE.iterdir() if p.is_dir())
check("sentences", [r[0] for r in leader_rows] == [l for l in LEADERS if l in shipped],
      "the sentence table does not list each supported leader language")


# the language table
def support(lang):
    own = "own" if has(lang, "day_1_month_1_events.dialog") else "en-US"
    day = own if has(lang, "today_in_history.intent") else "no"
    if not (has(lang, "births_in_history.intent") and has(lang, "deaths_in_history.intent")):
        people = "no"
    else:
        people = "own" if has(lang, "day_1_month_1_births.dialog") else "unknown date"
    year = own if has(lang, "year_in_history.intent") else "no"
    follow = "yes" if has(lang, "tell_me_more_intent.intent") else "no"
    return [day, people, year, follow]


order = LEADERS + [lang for lang in shipped if lang not in LEADERS]
rows = table("docs/voice-commands.md", ["Language", "Events of a day"])
check("languages", [r[0] for r in rows] == order, f"expected the rows {order}")
for row in rows:
    check("languages", row[1:] == support(row[0]), f"{row[0]}: code gives {support(row[0])}")

# BC words and failure dialogs
words = [row[0] for row in table("docs/voice-commands.md", ["Word before Christ"])]
check("bc words", words == lines(LOCALE / "en-US" / "year_bc.voc"), f"table lists {words}")
for _, name, text in table("docs/voice-commands.md", ["Situation"]):
    said = quoted(text)[0].rstrip(".")
    check("dialogs", said in dialog("en-US", name.strip("`")), f"{name}: {said!r}")
no_events = quoted(table("README.md", ["You say"])[-1][2])[0]
check("dialogs", no_events in dialog("en-US", "no_events_for_year"), f"{no_events!r}")

# day files
PER_DAY = re.compile(r"day_\d+_month_\d+_(births|deaths|events)\.dialog")
counts = {lang: sum(bool(PER_DAY.fullmatch(p.name)) for p in (LOCALE / lang).iterdir())
          for lang in shipped}
full = int(re.search(r"all (\d+) files", page("docs/data.md"))[1])
check("day files", set(counts.values()) == {0, full}, f"counts per language: {counts}")
check("day files", f"has {full} day files" in page("docs/index.md"), "index count differs")
without = [lang for lang in shipped if counts[lang] == 0]
named = re.search(r"translations of them\. (.+?) have no day files", page("docs/data.md"))[1]
check("day files", re.findall(r"`([^`]+)`", named) == without, f"without day files: {without}")

# the 1001 example
text = re.search(r'then "([^"]+)"', readme)[1]
events = [(p.name, line) for p in LOCALE.glob("en-US/day_*_events.dialog")
          for line in lines(p) if re.match(r"1001\b", line)]
check("example", events == [("day_1_month_1_events.dialog", f"1001 - {text}")],
      f"events of 1001: {events}")

# entry point, package, turns, settings
project = tomllib.loads(page("pyproject.toml"))["project"]
check("package", f"--prerelease=allow {project['name']}\n" in readme, "install line")
check("package", list(project["entry-points"]["ovos.plugin.skill"]) == [SKILL]
      and f"`{SKILL}`" in readme, "entry point")
turns = set(re.findall(r"turns_remaining=(\d+)", page("__init__.py")))
documented = set(re.findall(r"open for (\d+) turns", page("docs/voice-commands.md")))
check("turns", turns == documented, f"code {turns}, page {documented}")
check("settings", not any(isinstance(n, ast.Attribute) and n.attr == "settings" for n in ast.walk(tree)),
      "the code reads settings and the README says there are none")

print("compared: " + ", ".join(f"{k} {v}" for k, v in checked.items()))
for error in errors:
    print("DIFF " + error)
print(f"{sum(checked.values())} checks, {len(errors)} differences")
sys.exit(1 if errors else 0)
