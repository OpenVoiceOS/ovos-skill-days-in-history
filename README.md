# Today In History

<!-- agent-hint
covers: what the skill does, how to install it, what to say, and where the details are
source: __init__.py, locale/en-US/, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This [OpenVoiceOS](https://www.openvoiceos.org) skill tells you what happened on a day or in a year. It also tells you who was born on a day and who died on a day. The event data comes from [Wikipedia](https://www.wikipedia.org). The data is in the package, so the skill needs no network connection.

## Install

```bash
uv pip install --prerelease=allow ovos-skill-days-in-history
```

Run this command in the Python environment that runs OpenVoiceOS. Then restart OpenVoiceOS. Use `--prerelease=allow`, because the stable release 0.3.11 on PyPI cannot answer a question about a year.

The entry point is `ovos-skill-days-in-history.openvoiceos`, in the group `ovos.plugin.skill`. This is also the skill ID.

## What to say

| You say | Result | It answers |
| --- | --- | --- |
| "what happened today in history" | An event of today's date | The day and month, the year and the event |
| "who was born on june 16th" | A birth on 16 June | "june sixteenth", the year and the birth |
| "who died today" | A death on today's date | The day and month, the year and the death |
| "what happened in the year 1001" | An event of the year 1001 | "january first", the year, then "Grand Prince Stephen I of Hungary is named the first King of Hungary by Pope Sylvester II, probable." |
| "tell me more" | Another line of the same day | The year and the text |
| "what happened in the year 3" | The data has no event of the year 3 | "I don't know about anything that happened in this year" |

You can also ask in other languages. Some examples are "quem nasceu hoje na história" (pt-PT) and "qui est né aujourd'hui dans l'histoire" (fr-FR). Another is "wer wurde heute in der Geschichte geboren" (de-DE). See [the languages](docs/voice-commands.md#languages).

## Settings

The skill has no settings. It uses the language of the session. "Today" is the date in the configured time zone.

## Documentation

| Page | What you get there |
| --- | --- |
| [Voice commands](docs/voice-commands.md) | The intents, the answers, the follow-up and the languages |
| [Event data](docs/data.md) | The data files, the format of a line and the tests that guard them |
| [OVOS technical manual: Fun & Trivia skills](https://openvoiceos.github.io/beta-technical-manual/skill-examples-fun/) | This skill among the other OVOS skills |

## Credits

The historical data comes from [muffinista/really-simple-history-api](https://github.com/muffinista/really-simple-history-api). It is also available from [history.muffinlabs.com](https://history.muffinlabs.com/). The skill does not query Wikipedia or the muffinlabs API. [ovos-date-parser](https://github.com/OpenVoiceOS/ovos-date-parser) reads the date of a request, and `numtag` reads a year in words.

## License

The code has the Apache 2.0 license. See [LICENSE](LICENSE). The historical data has the CC BY-SA 3.0 license, the license that Wikipedia uses for its data.
