# Event data

<!-- agent-hint
covers: the day files, the format of a line, the year index, the language fallback, the data tests
source: __init__.py, locale/, test/
generated: no
verify: python3 docs/check_examples.py
see: voice-commands.md
-->

This page describes the files that hold the events and how the skill reads them. It is for translators and contributors.

## Day files

Each day has three files in the folder of a language:

```
locale/<lang>/day_<day>_month_<month>_births.dialog
locale/<lang>/day_<day>_month_<month>_deaths.dialog
locale/<lang>/day_<day>_month_<month>_events.dialog
```

A language with its own data has all 1098 files. The `en-US` files are the source, and the other languages are translations of them. `fa-IR`, `kab`, `oc-FR`, `pl-PL` and `ru-RU` have no day files.

A day file that starts with `# machine translation from en-US, unvouched` holds machine-written text that no speaker has checked. Some `.voc` files and `locale/kab/thats_all.dialog` start with the same comment. In the `.intent` files and the other `.dialog` files, a comment that starts with `# unvouched` marks such text.

## Format of a line

An `en-US` line has the year, then ` - `, then the text. Some translated lines have another dash, a colon or only a space after the year. A year before Christ has a mark after the number, for example `44 BC`. Some `en-US` lines have no year, and the skill does not change them.

The skill speaks the year in words. For example, in `en-US`, the line `44 BC - event` becomes "forty four b.c. - event". The line `44 AD - event` becomes "forty four - event". One other word can stand between the year and ` - `, such as `AD`, and the skill does not speak it. The skill drops this word also when it has a meaning, such as `batizado` (baptised) in `pt-PT`. [Issue #191](https://github.com/OpenVoiceOS/ovos-skill-days-in-history/issues/191) tracks this limit. The skill does not change the text after the separator.

In an answer about a day and in the follow-up, a line stays as it is in these cases:

- No separator follows the first number, as in `690s - ...` or `214/15 - ...`.
- Only a space follows the year, or the year and its mark before Christ, and the next word does not start with a capital letter. Examples are `452 or 453 - ...` in `en-US` and `99 AC provável - ...` in `pt-PT`. A year with one other word before ` - `, such as `4 AD - ...`, is not this case.

For the first answer about a day in the language of the request, the skill reads a line as a dialog template. In a template, `(a|b)` is a choice and `[a]` is optional. When a line is not a valid template, the skill logs a warning. It then picks a line of the same file at random and does not expand the brackets of that line. The skill puts the day and month before this line and reads its year as for other lines. The year answer and the follow-up do not read a line as a template.

## The year index

The skill builds a list of events by year at the first question about a year. It reads the `events` files only. It takes the lines that start with a year of 1 to 4 digits, with an optional mark before Christ. A dash, a colon or a space can follow the year. An answer about a year has the year in words.

The index takes the first number of a line as the year, also when the line starts with a range or a date. For example, the `en-US` line `452 or 453 - ...` answers for the year 452. [Issue #190](https://github.com/OpenVoiceOS/ovos-skill-days-in-history/issues/190) tracks this limit.

The skill keeps the list in memory for each language.

## Which language the skill reads

For events of a day, events of a year and the follow-up, the skill reads the files of the request's language. When that language has no day files, it reads the `en-US` files.

For births and deaths of a day, the skill reads the files of the request's language only.

## Tests that guard the data

| Test file | What it requires |
| --- | --- |
| `test/test_template_lint.py` | Each line of each `.dialog`, `.intent` and `.voc` file is a valid template |
| `test/test_per_day_dialogs_complete.py` | The set of day files is complete, and the recorded counts of bad lines are exact |
| `test/test_era_marks.py` | The skill knows each mark before Christ in the data |
| `test/test_day_content_is_askable.py` | A language with 100 or more day files has the intents to ask for them |
| `test/test_general_dialogs_per_locale.py` | Each language has `notfound`, `searching`, `thats_all` and `unknown_date` |

When you repair lines, lower the counts in `test/test_per_day_dialogs_complete.py` in the same commit.

## Source and license

The data comes from [muffinista/really-simple-history-api](https://github.com/muffinista/really-simple-history-api), and it has the CC BY-SA 3.0 license.

---

[← Prev](voice-commands.md) · [Home](index.md)
