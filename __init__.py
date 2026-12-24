import datetime
import glob
import os.path
import random
import re
from fractions import Fraction
from typing import Callable, Optional

from numtag import Reason, tag_numbers
from ovos_bus_client.session import SessionManager
from ovos_date_parser import extract_datetime, nice_date, nice_year
from ovos_spec_tools import MalformedTemplate
from ovos_utils import classproperty
from ovos_utils.log import LOG
from ovos_utils.process_utils import RuntimeRequirements
from ovos_utils.time import now_local
from ovos_workshop.decorators import intent_handler
from ovos_workshop.resource_files import locate_lang_directories
from ovos_workshop.skills.ovos import OVOSSkill


def spoken_day(month: int, day: int, lang: str) -> str:
    """The day and month in words, for example "december twenty-second"."""
    # nice_date drops the year when `now` shares it and says "today",
    # "tomorrow" or "yesterday" for a neighbouring day, so `now` sits in the
    # same year, six months away and at least two days apart from the day.
    # 2000 is a leap year, so 29 February exists.
    now = datetime.datetime(2000, (month + 5) % 12 + 1, 1 if day > 3 else 15)
    return nice_date(datetime.datetime(2000, month, day), lang=lang, now=now, include_weekday=False)


def dated_event(date: datetime.date) -> Callable[[str, str], str]:
    """Render callback that puts the day and month of `date` before an event line."""
    def render(line: str, lang: str) -> str:
        return f"{spoken_day(date.month, date.day, lang)}, {TodayInHistory.pronounce_year(line, lang)}"
    return render


class TodayInHistory(OVOSSkill):
    # {lang: {year: [(month, day, line)]}}, built from the day_*_events dialogs on first use
    _year_index = {}
    _era_re = None
    _line_re = None

    @classproperty
    def runtime_requirements(self):
        return RuntimeRequirements(
            internet_before_load=False,
            network_before_load=False,
            gui_before_load=False,
            requires_internet=False,
            requires_network=False,
            requires_gui=False,
            no_internet_fallback=True,
            no_network_fallback=True,
            no_gui_fallback=True,
        )

    def get_date(self, message):
        utt = message.data.get("date") or message.data["utterance"]
        try:
            date = extract_datetime(utt, lang=self.lang)[0]
        except Exception as e:
            date = now_local()
            if message.data.get("date"):
                LOG.exception(f"failed to extract date in {self.lang} from {utt}")
                # TODO - dedicated error dialog
                #  this likely indicated a missing language in lingua-franca
        return date

    def _speak_dialog_safe(self, dialog: str,
                            render_callback: Optional[Callable[[str, str], str]] = None) -> None:
        """Speak a `.dialog` resource, tolerating a malformed template line.

        The historical-event `.dialog` files are scraped from Wikipedia and
        occasionally contain a line that OVOS-INTENT-1's template grammar
        can't parse (e.g. a literal `(word)` parenthetical aside, which the
        grammar reads as an illegal single-branch alternation group). When
        `random.choice` picks exactly that line, the normal render path
        raises `ovos_spec_tools.expansion.MalformedTemplate` out of
        `speak_dialog`, which used to propagate out of the intent handler as
        a bare `skill.error` -- a bad line in a data file taking down the
        whole response instead of just that one sentence.

        Per the "tolerate at runtime, flag in CI" template-lint policy: the
        CI-side guard (`test/test_template_lint.py`) is what should actually
        catch and fix the bad line before it ships. This is just the safety
        net for whatever slips through anyway -- fall back to speaking the
        raw, unexpanded line (still correct, un-templated text) instead of
        raising through the handler.
        """
        try:
            self.speak_dialog(dialog, render_callback=render_callback)
        except MalformedTemplate as err:
            LOG.warning(f"malformed template in dialog '{dialog}': {err} -- "
                        f"falling back to the raw, unexpanded dialog line")
            path = self.find_resource(f"{dialog}.dialog", "dialog")
            if not path or not os.path.isfile(path):
                # nothing to fall back to either -- surface the original dialog
                self.speak_dialog("unknown_date")
                return
            with open(path, encoding="utf-8") as f:
                lines = [line.strip() for line in f
                         if line.strip() and not line.strip().startswith("#")]
            if not lines:
                self.speak_dialog("unknown_date")
                return
            raw = random.choice(lines)
            if render_callback is not None:
                try:
                    raw = render_callback(raw, self.lang)
                except Exception as cb_err:
                    LOG.warning(f"render_callback failed on raw fallback line: {cb_err}")
            self.speak(raw)

    def _day_dialog_exists(self, dialog: str) -> bool:
        """Whether the locale directory the loader binds ships this per-day dialog.

        For a missing resource the renderer returns the key, so `speak_dialog`
        would read "day_25_month_9_births" aloud. `kab` ships the births and
        deaths intents and no per-day files. The directory is resolved with
        `locate_lang_directories`, because `self.lang` may be a bare subtag such
        as `en` or `pt` that is no directory name, and only the first match
        counts, because that is the one the loader reads from.
        """
        directories = locate_lang_directories(self.lang, os.path.dirname(__file__))
        return bool(directories) and os.path.isfile(
            os.path.join(directories[0], f"{dialog}.dialog"))

    def _data_lang(self) -> str:
        """Language of the event data: the user's language when it ships the
        per-day dialogs, else en-US."""
        if self.find_resource("day_1_month_1_events.dialog", "dialog"):
            return self.lang
        return "en-US"

    def _dialog_lines(self, dialog: str, lang: Optional[str] = None) -> list:
        """Return the candidate lines of a `.dialog` resource, or `[]` if
        it can't be found -- used by the tell-me-more follow-up to pick an
        as-yet-unspoken line instead of the random-per-call choice
        `speak_dialog` makes internally."""
        path = self.find_resource(f"{dialog}.dialog", "dialog", lang)
        if not path or not os.path.isfile(path):
            return []
        with open(path, encoding="utf-8") as f:
            return [line.strip() for line in f
                    if line.strip() and not line.strip().startswith("#")]

    @intent_handler("deaths_in_history.intent")
    def handle_deaths_intent(self, message):
        date = self.get_date(message)
        dialog = f"day_{date.day}_month_{date.month}_deaths"
        if not self._day_dialog_exists(dialog):
            self.speak_dialog("unknown_date")
            SessionManager.get(message).remove_intent_context("prev_dialog", scope="shared")
        else:
            self._speak_dialog_safe(dialog, render_callback=dated_event(date))
            SessionManager.get(message).set_intent_context(
                "prev_dialog", {"value": dialog, "seen": []},
                scope="shared", turns_remaining=3)

    @classmethod
    def pronounce_year(cls, dialog: str, lang: str) -> str:
        """Put the year that starts an event line in words: "44 a.C. – text" gives
        "quarenta e quatro a.C. - text". A line with no such year stays as it is."""
        match = cls._line_start().match(dialog)
        # with no dash or colon, a small letter shows a date or a sentence:
        # "4 de març", "1942 patenterar Henry Ford"
        if not match or not (match["separator"].strip() or match["text"][0].isupper()):
            return dialog
        try:
            year = nice_year(datetime.datetime(int(match["year"]), 1, 1), lang=lang, bc=bool(match["era"]))
        except Exception as e:
            LOG.error(f"Failed to pronounce the year of dialog: {dialog} - {e}")
            return dialog
        return f"{year} - {match['text']}"

    @classmethod
    def _line_start(cls) -> re.Pattern:
        """Regex for the year, the era and the first separator of an event line.

        The translations of the data write "1945 - text", "1945 – text",
        "1945 — text", "1945: text" or "1945 text". One more word is legal
        before a dash: "33 AD - text", "1689 batizado - text". Text after the
        first separator is never split.
        """
        if cls._line_re is None:
            cls._line_re = re.compile(
                rf"(?P<year>\d{{1,4}})(?:\s+(?:(?P<era>{cls._era_pattern()})(?![^\W\d_])|\S+(?=\s+-\s)))?"
                r"(?:\s*\[\d+\])?(?P<separator>[\s\u200b]*[-\u2013\u2014\u2500:][\s\u200b]*|\s+)(?P<text>\S.*)",
                re.IGNORECASE)
        return cls._line_re

    @classmethod
    def _era_pattern(cls) -> str:
        """Regex for the before-Christ abbreviations of the shipped locales.

        The event data marks a year before Christ with an abbreviation between
        the number and the text, in the language of the data. The same words
        list the era of a question in year_bc.voc.
        """
        if cls._era_re is None:
            eras = set()
            for path in glob.glob(os.path.join(os.path.dirname(__file__), "locale", "*", "year_bc.voc")):
                with open(path, encoding="utf-8") as f:
                    for entry in f:
                        entry = re.sub(r"\s*([.-])\s*", r"\1", entry.strip().casefold())
                        if entry and " " not in entry:
                            eras.add(entry)
            cls._era_re = "|".join(
                re.escape(era).replace(r"\.", r"\.\s*") for era in sorted(eras, key=len, reverse=True))
        return cls._era_re

    def _events_by_year(self) -> dict:
        """{year: [(month, day, "YEAR - text")]}, a year before Christ as a negative number."""
        lang = self._data_lang()
        if lang not in self._year_index:
            index = {}
            for month in range(1, 13):
                for day in range(1, 32):
                    for line in self._dialog_lines(f"day_{day}_month_{month}_events", lang):
                        match = self._line_start().match(line)
                        if match:
                            number = int(match["year"])
                            era = " BC" if match["era"] else ""
                            year = -number if era else number
                            index.setdefault(year, []).append((month, day, f"{number}{era} - {match['text']}"))
            self._year_index[lang] = index
        return self._year_index[lang]

    def _get_year(self, message):
        """The year asked for, or None when the utterance names no whole number."""
        values = [entry["value"] for entry in message.data.get("typed_slots", {}).get("number", [])
                  if entry.get("name") == "year"]
        if not values:
            text = message.data["utterance"]
            # a lone article ("uma curiosidade") is no number
            mentions = [m for m in tag_numbers(text, self.lang)
                        if Reason.ARTICLE not in m.reasons]
            values = [Fraction(m.value) for m in mentions]
            if len(mentions) == 2:
                between = text[mentions[0].char_span[1]:mentions[1].char_span[0]].strip()
                if (not between and 0 < values[0] < 100 and 10 <= values[1] < 100) or \
                        (10 <= values[0] < 100 and 1 <= values[1] < 10 and between
                         and self.voc_match(between, "year_oh")):
                    values = [values[0] * 100 + values[1]]  # "fourteen ninety two", "nineteen oh five"
        if len(values) != 1 or not float(values[0]).is_integer():
            return None
        return int(values[0])

    @intent_handler("year_in_history.intent")
    def handle_year_in_history_intent(self, message):
        year = self._get_year(message)
        # the utterance normalizer spaces out dots: "v . chr" for "v. Chr."
        utterance = re.sub(r"\s*([.-])\s*", r"\1", message.data["utterance"])
        if year is not None and self.voc_match(utterance, "year_bc"):
            year = -year
        events = self._events_by_year().get(year)
        if not events:
            self.speak_dialog("no_events_for_year")
            return
        month, day, line = random.choice(events)
        lang = self._data_lang()
        spoken = self.pronounce_year(line, lang).replace(" - ", ": ", 1)
        self.speak(f"{spoken_day(month, day, lang)}, {spoken}")

    @intent_handler("births_in_history.intent")
    def handle_births_intent(self, message):
        date = self.get_date(message)
        dialog = f"day_{date.day}_month_{date.month}_births"
        if not self._day_dialog_exists(dialog):
            self.speak_dialog("unknown_date")
            SessionManager.get(message).remove_intent_context("prev_dialog", scope="shared")
            return
        self._speak_dialog_safe(dialog, render_callback=dated_event(date))
        SessionManager.get(message).set_intent_context(
            "prev_dialog", {"value": dialog, "seen": []},
            scope="shared", turns_remaining=3)

    @intent_handler("today_in_history.intent")
    def handle_today_in_history_intent(self, message):
        date = self.get_date(message)
        dialog = f"day_{date.day}_month_{date.month}_events"
        lang = self._data_lang()
        if lang != self.lang:
            lines = self._dialog_lines(dialog, lang)
            if not lines:
                self.speak_dialog("unknown_date")
                return
            self.speak(dated_event(date)(random.choice(lines), lang))
        else:
            self._speak_dialog_safe(dialog, render_callback=dated_event(date))
        SessionManager.get(message).set_intent_context(
            "prev_dialog", {"value": dialog, "seen": []},
            scope="shared", turns_remaining=3)

    @intent_handler("tell_me_more_intent.intent",
                    requires_context=[{"key": "prev_dialog", "scope": "shared"}])
    def handle_tell_me_more_intent(self, message):
        """ Handler for follow-up inquiries 'tell me more'
        enabled after initial response is complete

        NOTE: the gate has no backing vocab/keyword file -- it is only ever
        satisfied through context (SessionManager.set_intent_context),
        never from the utterance itself. The skill writes "prev_dialog"
        with scope="shared" (bare stored key), so the declaration above
        must also use the long-form {"key": ..., "scope": "shared"} --
        the short bare-string form defaults to "private" (OVOS-CONTEXT-1
        §6), which resolves to a different, skill-owner-prefixed stored
        key and would never see this entry. `message.data` does not
        reliably carry the stored value back, so read it from the
        session's `intent_context` map directly instead.

        The writer handlers set "prev_dialog" with turns_remaining=3, so
        the gate closes itself a few turns after a reading instead of
        staying open for the rest of the session -- the old Adapt context
        frame this replaces decayed the same way. scope="shared" is kept
        as-is here; whether it should become "private" (owner-scoped) is
        a separate design call left to the maintainer.
        """
        session = SessionManager.get(message)
        entry = (session.intent_context or {}).get("prev_dialog")
        state = entry["value"] if isinstance(entry, dict) else None
        dialog = state.get("value") if isinstance(state, dict) else None
        seen = state.get("seen", []) if isinstance(state, dict) else []
        lang = self._data_lang()
        unspoken = [line for line in self._dialog_lines(dialog, lang) if line not in seen] \
            if dialog else []
        if not unspoken:
            self.speak_dialog("thats_all")
            session.remove_intent_context("prev_dialog", scope="shared")
        else:
            line = random.choice(unspoken)
            rendered = self.pronounce_year(line, lang)
            self.speak(rendered)
            session.set_intent_context(
                "prev_dialog", {"value": dialog, "seen": seen + [line]},
                scope="shared", turns_remaining=entry.get("turns_remaining"))
