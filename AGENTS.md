# ovos-skill-days-in-history

An OVOS skill that speaks historical events, births and deaths of a day, and events of a year. The data is in `.dialog` files, so the skill needs no network.

## Map

| Path | Content |
| --- | --- |
| `__init__.py` | The whole skill: class `TodayInHistory`, five intent handlers |
| `locale/<lang>/day_<d>_month_<m>_<kind>.dialog` | The data. The `<kind>` is `births`, `deaths` or `events` |
| `locale/<lang>/*.intent` | Sentence templates |
| `locale/<lang>/*.blacklist` | Phrases that stop the intent of the same name |
| `locale/<lang>/year_bc.voc`, `year_oh.voc` | Words the year handler reads |
| `test/` | Unit tests of the handlers and of the locale files |
| `test/end2end/` | Intent routing tests with ovoscope, with golden and negative utterances |
| `docs/` | User and data documentation; `docs/check_examples.py` compares it with the source |
| `version.py` | The release workflow writes it. Do not edit it |

## Set up and test

The package maps the repository root to `ovos_skill_days_in_history`. The install below is not editable, so install again after a change to the code. CI installs the system packages `swig` and `libfann-dev`.

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow ".[test]"
.venv/bin/pytest test/test_era_marks.py
.venv/bin/pytest test/end2end/
ruff check .
python3 docs/check_examples.py
```

- `.github/workflows/build-tests.yml` builds the package and runs `pytest` on `test`.
- `.github/workflows/ovoscope.yml` runs `test/end2end/` and requires the Adapt pipeline.
- `.github/workflows/lint.yml` runs `ruff check`.
- `.github/workflows/skill-check.yml` fails when the `locale/en-US` directory is missing, or when `ovos-spec-lint` reports an error in `locale/`.

## Rules that tests enforce

- Each line of each `.dialog`, `.intent` and `.voc` file is a valid template (`test_template_lint.py`).
- A language with day files has all 1098 of them. When you repair lines, lower the counts in `test_per_day_dialogs_complete.py`. Never raise them.
- A language with 100 or more day files has the births, deaths, today and follow-up intents (`test_day_content_is_askable.py`).
- An intent file keeps `{date}` where the `en-US` file has it (same test).
- `fa-IR`, `kab`, `oc-FR`, `pl-PL` and `ru-RU` are the languages without day files. Update the lists in the tests when one of them gets data.
- Each language has `notfound`, `searching`, `thats_all` and `unknown_date`, and `searching` keeps `{day}` (`test_general_dialogs_per_locale.py`).
- The skill knows each mark before Christ in the data (`test_era_marks.py`).
- The skill speaks the year for each separator of the data and does not change the text after it (`test_year_separators.py`).
- Each language with intent files has a golden utterance file (`test/end2end/test_golden_utterances.py`).

## Facts that the code does not show

- The code speaks `no_events_for_year`, `thats_all` and `unknown_date`. It does not speak `notfound` or `searching`.
- The follow-up reads `prev_dialog` from `session.intent_context`, not from `message.data`.
