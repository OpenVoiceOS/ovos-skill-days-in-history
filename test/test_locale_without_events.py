"""A locale with no event data says so in its own language and reads no other events."""
import datetime
import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from ovos_bus_client.message import Message
from ovos_utils.log import LOG
from ovos_workshop.resource_files import SkillResources

import ovos_skill_days_in_history as skill_module
from ovos_skill_days_in_history import TodayInHistory

SKILL_DIR = Path(__file__).resolve().parents[1]
WITHOUT_EVENTS = ["fa-IR", "kab", "oc-FR", "pl-PL", "ru-RU"]
NO_LOCALE = "fi-FI"
DAY = "day_10_month_10_events"
SKILL_ID = "ovos-skill-days-in-history.openvoiceos"


class _Skill(TodayInHistory):
    """The real handlers and resource lookup, with the spoken text in a list."""
    lang = None
    log = LOG
    skill_id = SKILL_ID
    res_dir = str(SKILL_DIR)
    dialog_renderer = property(
        lambda self: SkillResources(self.res_dir, self.lang, skill_id=self.skill_id).dialog_renderer)

    def __init__(self, lang):
        self.lang = lang
        self.spoken = []

    def speak(self, utterance, *args, **kwargs):
        self.spoken.append(utterance)

    def get_date(self, message):
        return datetime.datetime(2000, 10, 10)

    def _get_year(self, message):
        return 1492

    def voc_match(self, *args, **kwargs):
        return False


def _lines(lang, dialog):
    text = (SKILL_DIR / "locale" / lang / f"{dialog}.dialog").read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")]


def _spoken(monkeypatch, handler, lang):
    """The one answer of `handler`, and the session it changed."""
    session = MagicMock(intent_context={f"{SKILL_ID}:prev_dialog": {
        "value": json.dumps({"value": DAY, "seen": []}), "turns_remaining": 3}})
    monkeypatch.setattr(skill_module.SessionManager, "get", lambda message=None: session)
    skill = _Skill(lang)
    handler(skill, Message("intent", {"utterance": "?"}))
    assert len(skill.spoken) == 1
    return skill.spoken[0], session


def test_the_list_holds_every_locale_without_events():
    assert WITHOUT_EVENTS == sorted(path.name for path in (SKILL_DIR / "locale").iterdir()
                                    if path.is_dir() and not list(path.glob("day_*_events.dialog")))


@pytest.mark.parametrize("lang", WITHOUT_EVENTS)
def test_a_day_question_gets_unknown_date(monkeypatch, lang):
    answer, session = _spoken(monkeypatch, TodayInHistory.handle_today_in_history_intent, lang)
    assert answer in _lines(lang, "unknown_date")
    session.set_intent_context.assert_not_called()
    session.remove_intent_context.assert_called_once_with("prev_dialog", owner_id=SKILL_ID)


@pytest.mark.parametrize("lang", WITHOUT_EVENTS)
def test_a_year_question_gets_no_events_for_year(monkeypatch, lang):
    answer, _ = _spoken(monkeypatch, TodayInHistory.handle_year_in_history_intent, lang)
    assert answer in _lines(lang, "no_events_for_year")


def test_a_year_question_logs_one_line_for_a_locale_without_events(monkeypatch):
    """find_resource logs an error for each file that it does not find."""
    log = MagicMock()
    monkeypatch.setattr(skill_module, "LOG", log)
    monkeypatch.setattr(_Skill, "log", log)
    monkeypatch.setattr(TodayInHistory, "_year_index", {})
    for _ in range(2):
        _spoken(monkeypatch, TodayInHistory.handle_year_in_history_intent, "kab")
    assert [call[0] for call in log.method_calls] == ["warning"]


@pytest.mark.parametrize("lang", WITHOUT_EVENTS)
def test_tell_me_more_after_a_language_switch_gets_thats_all(monkeypatch, lang):
    """The day was read in another language, so the context names a day dialog."""
    answer, _ = _spoken(monkeypatch, TodayInHistory.handle_tell_me_more_intent, lang)
    assert answer in _lines(lang, "thats_all")


@pytest.mark.parametrize("handler, dialog", [
    (TodayInHistory.handle_today_in_history_intent, "unknown_date"),
    (TodayInHistory.handle_year_in_history_intent, "no_events_for_year"),
    (TodayInHistory.handle_tell_me_more_intent, "thats_all"),
], ids=["day", "year", "more"])
def test_a_language_with_no_locale_gets_no_event(monkeypatch, handler, dialog):
    """There is no renderer for the language, and speak_dialog speaks the dialog name."""
    assert _Skill(NO_LOCALE).dialog_renderer is None
    answer, _ = _spoken(monkeypatch, handler, NO_LOCALE)
    assert answer == dialog


@pytest.mark.parametrize("lang, spoken_day", [("de-DE", "zehnter Oktober, "), ("en-US", "october tenth, ")])
def test_a_locale_with_events_reads_its_own(monkeypatch, lang, spoken_day):
    # the renderer writes a double or a narrow space as one space
    events = tuple(" ".join(line.split(" - ", 1)[1].split()) for line in _lines(lang, DAY))
    answer, session = _spoken(monkeypatch, TodayInHistory.handle_today_in_history_intent, lang)
    assert answer.startswith(spoken_day)
    assert " ".join(answer.split()).endswith(events)
    session.set_intent_context.assert_called_once_with(
        "prev_dialog", json.dumps({"value": DAY, "seen": []}), owner_id=SKILL_ID, turns_remaining=3)

    more, _ = _spoken(monkeypatch, TodayInHistory.handle_tell_me_more_intent, lang)
    assert " ".join(more.split()).endswith(events)
