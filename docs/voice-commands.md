# Voice commands

<!-- agent-hint
covers: intents, answers, date and year reading, the follow-up, the language table
source: __init__.py, locale/
generated: no
verify: python3 docs/check_examples.py
see: data.md
-->

This page lists what you can ask and what the skill answers. It also shows which languages work.

## Intents

| Intent | What it answers | You can say |
| --- | --- | --- |
| `today_in_history.intent` | An event of a day | "on this day in history" |
| `births_in_history.intent` | A birth on a day | "who was born on june 16th" |
| `deaths_in_history.intent` | A death on a day | "who died today" |
| `year_in_history.intent` | An event of a year | "what happened in the year 1001" |
| `tell_me_more_intent.intent` | Another line after an answer about a day | "one more" |

The sentence templates are in the `.intent` files of each language. This command prints the English templates:

```bash
cat locale/en-US/*.intent
```

In a template, `(a|b)` is a choice and `[a]` is optional. A `.blacklist` file next to an intent file holds phrases that stop that intent. Your intent pipeline decides if a sentence that is near a template also matches.

## The date of a request

The skill reads a date from the request. Only the day and the month count. For example, "what is special about tomorrow" asks about the date of tomorrow.

When the skill finds no date in the request, it uses today. It also uses today when it cannot read the date. "Today" is the date in the configured time zone.

The answer about a day starts with the day and month, such as "december twenty-second". Then it gives one line of that day, picked at random.

## The year of a request

The request must hold one whole number. The number can be in words, for example "fourteen ninety two" or "nineteen oh five" in English.

The skill speaks one event of that year, picked at random. The answer starts with the day and month of the event, then the year and a colon, then the event. Births and deaths are not part of this answer.

For a year before Christ, add one of the words of the `year_bc.voc` file of your language. `kab` has no such file, so no word in a Kabyle request marks a year before Christ. [Issue #189](https://github.com/OpenVoiceOS/ovos-skill-days-in-history/issues/189) tracks this limit. These are the English words:

| Word before Christ |
| --- |
| bc |
| b.c. |
| bce |
| before christ |
| before the common era |

A request that gives no single whole number, such as a request with a fraction, gets the answer for a year without events.

## The follow-up

After an answer about the events, births or deaths of a day, say "tell me more". The skill reads another line of the same day. It gives the year and the text, without the day and month.

- A follow-up does not repeat a line of an earlier follow-up. It can repeat the line of the first answer. [Issue #188](https://github.com/OpenVoiceOS/ovos-skill-days-in-history/issues/188) tracks this repeat.
- The follow-up stays open for 3 turns after the answer about the day. A follow-up uses one turn and does not reset the count.
- An answer about a year does not open a follow-up.

The state is the intent context entry `prev_dialog` of the session, with the shared scope. [Issue #178](https://github.com/OpenVoiceOS/ovos-skill-days-in-history/issues/178) tracks the shared scope.

## When there is no answer

| Situation | Dialog file | English text |
| --- | --- | --- |
| The data has no event of the year, or the request holds no single whole year | `no_events_for_year` | "I don't know about anything that happened in this year" |
| Births or deaths in a language that has the intent and no day files | `unknown_date` | "I don't know about anything that happened in this date" |
| No line remains for a follow-up | `thats_all` | "That's all the information I can find." |

## Languages

In this table, `own` means that the answer is in the language of the request. `en-US` means that the request works and the event is in English. `unknown date` means that the request matches and the skill has no data to answer it. `no` means that the skill has no intent for it.

| Language | Events of a day | Births and deaths of a day | Events of a year | Follow-up |
| --- | --- | --- | --- | --- |
| pt-PT | own | own | own | yes |
| pt-BR | own | own | own | yes |
| es-CO | own | own | own | yes |
| fr-FR | own | own | own | yes |
| it-IT | own | own | own | yes |
| de-DE | own | own | own | yes |
| nl-NL | own | own | own | yes |
| da-DK | own | own | own | yes |
| kab | en-US | unknown date | en-US | yes |
| hi-IN | no | no | no | no |
| bn-IN | no | no | no | no |
| mwr | no | no | no | no |
| ca-ES | own | own | own | yes |
| en-US | own | own | own | yes |
| es-ES | own | own | own | yes |
| eu-ES | own | own | own | yes |
| fa-IR | en-US | no | en-US | no |
| gl-ES | own | own | own | yes |
| oc-FR | en-US | no | en-US | no |
| pl-PL | en-US | no | en-US | no |
| ru-RU | en-US | no | en-US | no |
| sv-SE | own | own | own | yes |

Here is one sentence for each of the first nine languages in the table:

| Language | You can say |
| --- | --- |
| pt-PT | "quem nasceu hoje na história" |
| pt-BR | "quem morreu hoje na história" |
| es-CO | "Quién nació hoy en la historia" |
| fr-FR | "qui est né aujourd'hui dans l'histoire" |
| it-IT | "chi è morto oggi" |
| de-DE | "wer wurde heute in der Geschichte geboren" |
| nl-NL | "wie is vandaag geboren" |
| da-DK | "hvem døde i dag" |
| kab | "D acu i yeḍran ass-a deg umezruy?" |

---

[← Prev](index.md) · [Home](index.md) · [Next →](data.md)
