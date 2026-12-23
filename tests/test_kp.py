"""Checks against references calculated here, separately from the package."""

import json
import math
import random
import threading
import warnings
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from zoneinfo import ZoneInfo

import pytest
import swisseph as swe

from kp_astrology import (EVENT_FORMULAS, EphemerisWarning, EventFormula, KPChart,
                          resolve_lords)
from kp_astrology import engine as kp
from kp_astrology.__main__ import main

DELHI = (28.6139, 77.2090)
BIRTH = datetime(1990, 8, 15, 10, 30)
YEARS = dict(Ketu=7, Venus=20, Sun=6, Moon=10, Mars=7, Rahu=18, Jupiter=16, Saturn=19, Mercury=17)
ORDER = list(YEARS)
LORD_OF_DAY = ["Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun"]   # Monday first


def delhi():
    return KPChart(BIRTH, *DELHI, tz="Asia/Kolkata")


def some_charts(n, seed=5):
    rnd = random.Random(seed)
    for _ in range(n):
        yield KPChart(datetime(rnd.randint(1900, 2100), rnd.randint(1, 12), rnd.randint(1, 28),
                               rnd.randint(0, 23), rnd.randint(0, 59)),
                      rnd.uniform(-55, 60), rnd.uniform(-180, 180), tz=rnd.choice([-8, 0, 5.5, 10]))


# ---- the sub division -------------------------------------------------------
def exact_lords(lon: Fraction):
    """star, sub and sub-sub lord by walking down in exact fractions."""
    span = Fraction(360, 27)
    n = lon // span
    lords, start, lord = [ORDER[n % 9]], n * span, ORDER[n % 9]
    for _ in range(2):
        i = ORDER.index(lord)
        for k in range(9):
            lord = ORDER[(i + k) % 9]
            part = span * Fraction(YEARS[lord], 120)
            if lon < start + part:
                break
            start += part
        span = part
        lords.append(lord)
    return tuple(lords)


def test_lords_against_exact_fractions():
    rnd = random.Random(1)
    points = [rnd.uniform(0, 360) for _ in range(20000)]
    points += [r["start"] for r in kp.build_horary_249()]            # the boundaries
    points += [math.nextafter(r["end"], 0) for r in kp.build_horary_249()]
    for lon in points:
        c = resolve_lords(lon)
        assert (c.star_lord, c.sub_lord, c.sub_sub_lord) == exact_lords(Fraction(lon)), lon


def test_249_divisions():
    rows = kp.build_horary_249()
    assert len(rows) == 249
    assert rows[0]["start"] == 0 and rows[-1]["end"] == 360
    assert all(a["end"] == b["start"] for a, b in zip(rows, rows[1:]))
    assert all(int(r["start"] // 30) == int(math.nextafter(r["end"], 0) // 30) for r in rows)


# ---- the sky ----------------------------------------------------------------
def test_placidus_cusps_by_definition():
    """A Placidus cusp is the point whose distance from the meridian is a set
    fraction of its own semi-arc. Checked from the definition, for cusps 11, 12,
    2 and 3; 1 and 10 must rise and culminate."""
    for c in some_charts(60):
        eps = math.radians(swe.calc_ut(c.jd, swe.ECL_NUT)[0][0])
        armc = swe.sidtime(c.jd) * 15 + c.longitude
        swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
        ayan = swe.get_ayanamsa_ut(c.jd)
        nut = swe.calc_ut(c.jd, swe.ECL_NUT)[0][2]
        for house, fraction, below in ((1, 1, 0), (10, 0, 0), (11, 1/3, 0), (12, 2/3, 0),
                                       (2, 2/3, 1), (3, 1/3, 1)):
            lon = math.radians(c.cusps[house].longitude + ayan + nut)
            ra = math.degrees(math.atan2(math.sin(lon) * math.cos(eps), math.cos(lon)))
            dec = math.asin(math.sin(eps) * math.sin(lon))
            semi = math.degrees(math.acos(-math.tan(math.radians(c.latitude)) * math.tan(dec)))
            want = armc + 180 - fraction * (180 - semi) if below else armc + fraction * semi
            assert abs((ra - want + 180) % 360 - 180) < 0.01, (c, house)


def test_day_lord_runs_from_sunrise():
    def by_listing(c):
        t, last = c.jd - 3, None
        while True:
            s = swe.rise_trans(t, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER,
                               (c.longitude, c.latitude, 0), 0, 0, swe.FLG_SWIEPH)[1][0]
            if s > c.jd:
                break
            last, t = s, s + 0.02
        local = c.when + timedelta(hours=c.longitude / 15) - c.when.utcoffset() \
            - timedelta(days=c.jd - last)
        return LORD_OF_DAY[local.weekday()]
    for c in some_charts(400):
        assert c.ruling_planets().day_lord == by_listing(c), c


@pytest.mark.parametrize("place, tz, clock, lord", [
    # Wednesday 23 December 2026: Mercury's day once the Sun is up
    (DELHI, "Asia/Kolkata", (23, 6, 10), "Mars"),          # before sunrise: still Tuesday
    (DELHI, "Asia/Kolkata", (23, 8, 0), "Mercury"),
    (DELHI, "Asia/Kolkata", (24, 0, 30), "Mercury"),
    ((40.71, -74.01), "America/New_York", (23, 6, 0), "Mars"),
    ((40.71, -74.01), "America/New_York", (23, 22, 0), "Mercury"),
    ((-36.85, 174.76), "Pacific/Auckland", (23, 9, 0), "Mercury"),
])
def test_day_lord_examples(place, tz, clock, lord):
    c = KPChart(datetime(2026, 12, *clock), *place, tz=tz)
    assert c.ruling_planets().day_lord == lord


def test_exact_data_files_in_every_thread_and_ayanamsa_restored():
    want = delhi().to_dict()
    got = []

    def work():
        swe.set_sid_mode(swe.SIDM_LAHIRI)              # another program's choice
        with warnings.catch_warnings():
            warnings.simplefilter("error", EphemerisWarning)
            got.append(delhi().to_dict())
    threads = [threading.Thread(target=work) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert got == [want] * 6


def test_warns_outside_the_data_files():
    with pytest.warns(EphemerisWarning):
        KPChart(datetime(1700, 1, 1, 12), *DELHI, tz=5.5)


# ---- significators ----------------------------------------------------------
def test_house_table_and_planet_view_agree():
    for c in some_charts(150):
        for house in range(1, 13):
            listed = set(c.significators(house).ranked())
            assert listed == {p for p in c.planets if house in c.signifies(p)}, (c, house)


def test_significator_levels():
    c = delhi()
    for house in range(1, 13):
        s = c.significators(house)
        occupants = [n for n, p in c.planets.items() if p.house == house]
        owner = c.cusps[house].chain.sign_lord
        assert set(occupants) <= set(s.B) and s.D[0] == owner
        assert {n for n, p in c.planets.items() if p.chain.star_lord in occupants} <= set(s.A)
        assert {n for n, p in c.planets.items() if p.chain.star_lord == owner} <= set(s.C)


# ---- dasha ------------------------------------------------------------------
def test_dasha():
    for c in some_charts(40):
        moon = Fraction(c.planets["Moon"].longitude) / Fraction(360, 27)
        first = ORDER[int(moon) % 9]
        left = float(1 - moon % 1) * YEARS[first] * 365.25
        d = c.dasha(3)
        assert d[0].lord == first and d[0].start == c.when
        assert abs((d[0].end - d[0].start) / timedelta(days=1) - left) < 1e-4
        for a, b in zip(d, d[1:]):
            assert a.end == b.start and ORDER[(ORDER.index(a.lord) + 1) % 9] == b.lord
            assert abs((b.end - b.start) / timedelta(days=1) - YEARS[b.lord] * 365.25) < 1e-4
            assert [x.lord for x in b.children][0] == b.lord and len(b.children) == 9
            assert abs(b.children[-1].end - b.end) < timedelta(seconds=1)


def test_dasha_at():
    c = delhi()
    now = datetime(2026, 12, 23, tzinfo=timezone.utc)
    chain = c.dasha_at(now)
    assert len(chain) == 4 and all(p.start <= now < p.end for p in chain)
    assert c.dasha_at(datetime(1980, 1, 1)) == []


# ---- matters and timing -----------------------------------------------------
def test_periods_only_for_promised_matters_and_in_order():
    for c in some_charts(25):
        for event in EVENT_FORMULAS:
            found = c.periods(event)
            if not c.promise(event).promised:
                assert found == []
            assert [w.score for w in found] == sorted((w.score for w in found), reverse=True)
            for w in found:
                for lord in (w.maha, w.bhukti, w.antara):
                    assert set(EVENT_FORMULAS[event].group) & set(c.signifies(lord))
                mid = w.start + (w.end - w.start) / 2
                assert [p.lord for p in c.dasha_at(mid, 3)] == [w.maha, w.bhukti, w.antara]


def test_own_event_formula():
    c = delhi()
    same = EventFormula("Mine", 7, [2, 11], negating=[1, 6, 10])
    assert c.promise(same).strength == c.promise("marriage").strength
    assert c.periods(same) == c.periods("marriage")
    with pytest.raises(ValueError):
        c.promise("lottery")


def test_moon_windows_begin_and_end_at_star_boundaries():
    c = KPChart(BIRTH, 40.71, -74.01, tz="America/New_York")
    start, end = datetime(2027, 3, 1), datetime(2027, 4, 1)       # clocks change on 14 March
    found = c.moon_windows("marriage", start, end)
    assert found and {w.start.utcoffset() for w in found} == {timedelta(hours=-5),
                                                              timedelta(hours=-4)}
    swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
    for w in found:
        for t, turn in ((w.start, 0), (w.end, 1)):
            u = t.astimezone(timezone.utc)
            jd = swe.julday(u.year, u.month, u.day, u.hour + u.minute / 60 + u.second / 3600)
            lon = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL | swe.FLG_SWIEPH | swe.FLG_TRUEPOS)[0][0]
            off = (lon + 20 / 3) % (40 / 3) - 20 / 3
            assert abs(off) < 0.001                                # about 6 seconds of time
        assert w.star_lord in set().union(*(c.significators(h).ranked() for h in (7, 2, 11)))


# ---- horary -----------------------------------------------------------------
def test_horary():
    when = datetime(2026, 12, 23, 15, 6, tzinfo=ZoneInfo("Asia/Kolkata"))
    natal = KPChart(when, *DELHI)
    rows = kp.build_horary_249()
    for number in (1, 100, 147, 249):
        c = KPChart.horary(number, when, *DELHI)
        asc = c.cusps[1]
        assert rows[number - 1]["start"] < asc.longitude < rows[number - 1]["end"]
        assert asc.chain.sub_lord == rows[number - 1]["sub_lord"]
        assert {n: p.longitude for n, p in c.planets.items()} == \
               {n: p.longitude for n, p in natal.planets.items()}
        assert all(w.start < when + timedelta(days=12 * 366) for w in c.periods("marriage"))
    for bad in (0, 250):
        with pytest.raises(ValueError):
            KPChart.horary(bad, when, *DELHI)


# ---- interface --------------------------------------------------------------
def test_time_zones_are_equivalent():
    want = delhi().to_dict()["planets"]
    for c in (KPChart(BIRTH, *DELHI, tz=5.5),
              KPChart(BIRTH.replace(tzinfo=ZoneInfo("Asia/Kolkata")), *DELHI),
              KPChart(datetime(1990, 8, 15, 5, 0, tzinfo=timezone.utc), *DELHI)):
        assert c.to_dict()["planets"] == want


def test_bad_input():
    with pytest.raises(ValueError, match="time zone"):
        KPChart(BIRTH, *DELHI)
    with pytest.raises(ValueError, match="polar"):
        KPChart(BIRTH, 70, 20, tz=1)
    with pytest.raises(ValueError, match="latitude"):
        KPChart(BIRTH, 95, 20, tz=1)
    with pytest.raises(ValueError):
        delhi().moon_windows("marriage", datetime(2027, 1, 1), datetime(2029, 1, 1))


def test_command_line(capsys):
    args = ["1990-08-15", "10:30", "28.6139", "77.2090", "--tz", "Asia/Kolkata"]
    assert main(args) == 0 and "28°48'19.4\"" in capsys.readouterr().out
    assert main(args + ["--json"]) == 0
    assert json.loads(capsys.readouterr().out)["cusps"]["7"]["sub_lord"] == "Saturn"
    assert main(args[:2] + ["70", "20", "--tz", "1"]) == 2
    assert main(args[:4] + ["--tz", "Mars/Base"]) == 2
