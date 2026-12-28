"""The year of an event line is spoken for each separator of the event data, and
the text after the first separator does not change."""
import pytest

from ovos_skill_days_in_history import TodayInHistory

FORMS = [
    # a dash or a colon inside the text of the event
    ("sv-SE", "1961 - Leif Garretts födelsedag, skådespelare och TV - personlighet",
     "nittonhundrasextioett - Leif Garretts födelsedag, skådespelare och TV - personlighet"),
    ("en-US", "1977 - Star Wars: Episode IV - A New Hope, is released",
     "nineteen seventy-seven - Star Wars: Episode IV - A New Hope, is released"),
    ("es-ES", "1982 - Muerte de Miguel Ydígoras Fuentes, 1958 - 1963",
     "mil novecientos ochenta y dos - Muerte de Miguel Ydígoras Fuentes, 1958 - 1963"),
    ("pt-BR", "685 a.C. - Período da Primavera e Outono: Batalha de Qianshi - fim",
     "seiscentos e oitenta e cinco antes de Cristo - Período da Primavera e Outono: Batalha de Qianshi - fim"),
    # the other separators
    ("pt-PT", "1931 – Wiley Post e Harold Gatty", "mil novecentos e trinta e um - Wiley Post e Harold Gatty"),
    ("pt-PT", "1942 — Segunda Guerra Mundial: a zona livre",
     "mil novecentos e quarenta e dois - Segunda Guerra Mundial: a zona livre"),
    ("ca-ES", "1945: Aniversari de Türkan Şoray", "mil nou-cents quaranta-cinc - Aniversari de Türkan Şoray"),
    ("pt-PT", "1876 \u200b\u200b- Aniversário de Paul Henry",
     "mil oitocentos e setenta e seis - Aniversário de Paul Henry"),
    ("sv-SE", "1891-Eppa Rixeys födelsedag", "artonhundranittioett - Eppa Rixeys födelsedag"),
    ("pt-BR", "2006 Morte de Betty Comden", "dois mil e seis - Morte de Betty Comden"),
    # a reference mark of the source after the era
    ("en-US", "44 BC[2] - Event", "forty-four before Christ - Event"),
]


@pytest.mark.parametrize("lang, line, spoken", FORMS)
def test_the_year_is_spoken_and_the_text_stays(lang, line, spoken):
    assert TodayInHistory.pronounce_year(line, lang) == spoken


@pytest.mark.parametrize("lang, line", [
    ("ca-ES", "4 de març, Nova York, EUA: Coleman Mellett, guitarrista"),
    ("ca-ES", "31 d'agost, Estocolm: Stefan Liv, jugador"),
    ("ca-ES", "543 o 547 - Mort de Benet de Núrsia"),
    ("de-DE", "1. Weltkrieg - Das Königreich Rumänien unterzeichnet"),
    ("en-US", "214/15 - Birthday of Aurelian, Roman emperor"),
    ("fr-FR", "690s - Mort de Jonatus"),
    ("en-US", "Mark Jones, English footballer, b. 1933."),
    # the year is a part of the sentence
    ("sv-SE", "1942 patenterar Henry Ford en sojabil"),
])
def test_a_line_with_no_year_of_its_own_stays(lang, line):
    assert TodayInHistory.pronounce_year(line, lang) == line
