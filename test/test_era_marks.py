"""A year before Christ keeps its era when the year is spoken, whichever mark the data has."""
import re
from pathlib import Path

import pytest

from ovos_skill_days_in_history import TodayInHistory

LOCALE = Path(__file__).parents[1] / "locale"
# The marks after Christ. A year after Christ is spoken with no era.
AFTER = {"ad", "ce", "dc", "d.c.", "e.kr."}
# A second word that is no era: "baptised", "probable", "estimated", old and new
# style dates, and lines that start with a day or a century.
NO_ERA = {"batizado", "provável", "estimado", "os", "ns", "ac provável",
          "de desembre", "de març", "baino lehen"}


@pytest.mark.parametrize("lang, mark, spoken", [
    ("en-US", "BC", "forty-four before Christ"),
    ("en-US", "BCE", "forty-four before Christ"),
    ("ca-ES", "aC", "quaranta-quatre abans de Crist"),
    ("da-DK", "f.Kr.", "fireogfyrre før Kristus"),
    ("da-DK", "fvt", "fireogfyrre før Kristus"),
    ("it-IT", "a.C.", "quarantaquattro avanti Cristo"),
    ("it-IT", "aC", "quarantaquattro avanti Cristo"),
    ("nl-NL", "V.CHR.", "vierenveertig voor Christus"),
    ("pt-BR", "a.C.", "quarenta e quatro antes de Cristo"),
    ("pt-PT", "AC", "quarenta e quatro antes de Cristo"),
    ("pt-PT", "AEC", "quarenta e quatro antes de Cristo"),
    ("de-DE", "v. Chr.", "vierundvierzig vor Christus"),
    ("sv-SE", "f.Kr.", "fyrtiofyra före Kristus"),
])
def test_the_era_is_spoken(lang, mark, spoken):
    assert TodayInHistory.pronounce_year(f"44 {mark} - event", lang) == f"{spoken} - event"


@pytest.mark.parametrize("lang, mark, spoken", [
    ("en-US", "AD", "forty-four"), ("en-US", "CE", "forty-four"),
    ("pt-PT", "DC", "quarenta e quatro"), ("da-DK", "e.Kr.", "fireogfyrre"),
])
def test_a_year_after_christ_has_no_era(lang, mark, spoken):
    assert TodayInHistory.pronounce_year(f"44 {mark} - event", lang) == f"{spoken} - event"


def test_a_language_with_no_era_word_keeps_the_mark():
    assert TodayInHistory.pronounce_year("44 BC - event", "kab") == "44 BC - event"


def test_every_mark_of_the_event_data_is_known():
    unknown = set()
    for path in LOCALE.glob("*/**/day_*_month_*.dialog"):
        for line in path.read_text(encoding="utf-8").splitlines():
            match = re.match(r"\d{1,4} ([^\W\d]\D{0,11}) - ", line)
            if match and match[1].casefold() not in AFTER | NO_ERA and \
                    not re.fullmatch(TodayInHistory._era_pattern(), match[1], re.IGNORECASE):
                unknown.add((path.relative_to(LOCALE).parts[0], match[1]))
    assert unknown == set()
