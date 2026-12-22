"""An answer names the day and month it was read for.

The event lines carry the year only, so a user who asks for "gestern" cannot
tell which day the skill read.
"""
import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

import ovos_skill_days_in_history as skill_module
from ovos_skill_days_in_history import TodayInHistory

LOCALES = sorted(path.name for path in (Path(__file__).parents[1] / "locale").iterdir() if path.is_dir())
HANDLERS = {
    "events": TodayInHistory.handle_today_in_history_intent,
    "births": TodayInHistory.handle_births_intent,
    "deaths": TodayInHistory.handle_deaths_intent,
}
LINE = "1066 - the event"


def _answer(monkeypatch, handler, lang, date, data_lang=None):
    monkeypatch.setattr(skill_module, "SessionManager", MagicMock())
    spoken = []
    fake = SimpleNamespace(
        lang=lang,
        get_date=lambda message: date,
        speak=spoken.append,
        pronounce_year=TodayInHistory.pronounce_year,
        _data_lang=lambda: data_lang or lang,
        _day_dialog_exists=lambda dialog: True,
        _dialog_lines=lambda dialog, lang: [LINE],
        _speak_dialog_safe=lambda dialog, render_callback: spoken.append(render_callback(LINE, lang)),
    )
    handler(fake, MagicMock())
    assert len(spoken) == 1
    return spoken[0]


@pytest.mark.xfail(strict=True, reason="OpenVoiceOS/ovos-skill-days-in-history#140")
@pytest.mark.parametrize("handler", HANDLERS.values(), ids=HANDLERS)
@pytest.mark.parametrize("lang, month, day, spoken_day", [
    ("en-US", 12, 22, "december twenty-second"),
    ("en-US", 1, 1, "january first"),
    ("de-DE", 12, 22, "zweiundzwanzigster Dezember"),
    ("de-DE", 2, 29, "neunundzwanzigster Februar"),
    ("pt-PT", 1, 2, "dois de janeiro"),
])
def test_answer_starts_with_the_day_and_month(monkeypatch, handler, lang, month, day, spoken_day):
    answer = _answer(monkeypatch, handler, lang, datetime.datetime(2028, month, day))
    assert answer == f"{spoken_day}, {TodayInHistory.pronounce_year(LINE, lang)}"


@pytest.mark.xfail(strict=True, reason="OpenVoiceOS/ovos-skill-days-in-history#140")
@pytest.mark.parametrize("lang", LOCALES)
def test_every_locale_tells_two_days_apart(monkeypatch, lang):
    """Today and tomorrow included: the day is never "today" or "tomorrow"."""
    today = datetime.datetime.now()
    answers = {_answer(monkeypatch, HANDLERS["events"], lang, today + datetime.timedelta(days=offset))
               for offset in range(0, 330, 11)}
    assert len(answers) == 30


@pytest.mark.xfail(strict=True, reason="OpenVoiceOS/ovos-skill-days-in-history#140")
def test_the_day_is_in_the_language_of_the_event(monkeypatch):
    """A locale with no events reads the en-US ones."""
    answer = _answer(monkeypatch, HANDLERS["events"], "pl-PL",
                     datetime.datetime(2028, 12, 22), data_lang="en-US")
    assert answer.startswith("december twenty-second, ")
