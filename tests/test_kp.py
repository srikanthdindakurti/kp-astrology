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
from kp_astrology import dasha as kd
from kp_astrology import engine as kp
from kp_astrology import horary, transit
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


def lords(lon):
    c = resolve_lords(lon)
    return c.sign_lord, c.star_lord, c.sub_lord


def sun_at(*when, tz=5.5):
    return lords(kp.sun_longitude(kp.julian_day(*when, 0, tz)))


# ---- Krishnamurti's own printed examples ------------------------------------
@pytest.mark.parametrize("number, sign, degrees", [
    (145, "Libra", (29, 26, 40)),              # Reader III, pp. 368-372
    (206, "Capricorn", (26, 6, 40)),           # Reader III, p. 492
    (203, "Capricorn", (22, 40, 0)),           # Astrology and Athrishta: "the beginning of the sub"
    (150, "Scorpio", (5, 26, 40)),             # K. Subramaniam, Astrology for Beginners, vol. 5
    (248, "Pisces", (26, 6, 40)),              # A. Dutta, Lecture Note, example 2
])
def test_printed_ascendants_of_horary_numbers(number, sign, degrees):
    c = KPChart.horary(number, datetime(2026, 12, 23, 15, 6), *DELHI, tz=5.5).cusps[1].chain
    d, m, s = degrees
    assert c.sign == sign and abs(c.longitude % 30 - (d + m / 60 + s / 3600)) < 1e-9


def test_reinstatement_example():
    """Reader III, pp. 368-372: number 145, 23 July 1970, 10:31 pm, 22-54 N 88-25 E."""
    c = KPChart.horary(145, datetime(1970, 7, 23, 22, 31), 22.9, 88 + 25 / 60, tz=5.5)
    assert {n: p.house for n, p in c.planets.items()} == dict(
        Moon=5, Saturn=6, Jupiter=11, Venus=10, Ketu=10, Rahu=4, Sun=9, Mars=9, Mercury=9)
    assert c.cusps[11].chain.sub_lord == "Mercury"
    rp = c.ruling_planets()
    assert (rp.lagna_sign_lord, rp.moon_sign_lord, rp.moon_star_lord, rp.day_lord) == \
        ("Jupiter", "Jupiter", "Saturn", "Jupiter")
    # "in Saturn's sign and aspected by Jupiter": Rahu joins the ruling planets, Ketu does not
    assert rp.node_agents == {"Rahu": ["Jupiter", "Saturn"]}
    assert ("Saturn", "sign") in c.acts_for("Rahu") and ("Jupiter", "aspect") in c.acts_for("Rahu")


def test_first_salary_example():
    """Reader III, pp. 366-368: number 150, 14 August 1970, 7:30 am, 28-38 N."""
    c = KPChart.horary(150, datetime(1970, 8, 14, 7, 30), 28 + 38 / 60, 77.2, tz=5.5)
    rp = c.ruling_planets()
    assert (rp.day_lord, rp.moon_star_lord, rp.moon_sign_lord, rp.lagna_sign_lord,
            rp.lagna_star_lord) == ("Venus", "Venus", "Jupiter", "Sun", "Venus")
    assert {n: c.planets[n].chain.sub_lord for n in
            ("Venus", "Moon", "Saturn", "Mercury", "Mars", "Sun", "Jupiter")} == dict(
        Venus="Rahu", Moon="Venus", Saturn="Mars", Mercury="Mercury", Mars="Mars",
        Sun="Jupiter", Jupiter="Moon")
    assert "Saturn" in dict(c.acts_for("Rahu")) and "Sun" in dict(c.acts_for("Ketu"))
    # the Sun reaches the point of the lagna lord, Venus and Jupiter on the day he names
    assert sun_at(1970, 9, 7, 6, 0) == ("Sun", "Venus", "Jupiter")


def test_transit_examples():
    # Reader III, pp. 374-377: transfer on 27 February 1969, Sun > Saturn > Rahu > Ketu
    assert sun_at(1969, 2, 27, 6, 0) == ("Saturn", "Rahu", "Ketu")
    day = datetime(1969, 2, 27)
    sun, moon = transit.scan([(frozenset(("Sun", "Saturn", "Rahu", "Ketu")), day,
                               day + timedelta(days=1))], 5.5)
    assert [(w.sign_lord, w.star_lord, w.sub_lord) for w in sun] == [("Saturn", "Rahu", "Ketu")]
    assert any(w.quality == "strong" and w.star_lord == "Rahu" for w in moon)
    # its dasha: born 13 August 1942, 7:00 am; he counts the bhukti from 18 May 1968
    c = KPChart(datetime(1942, 8, 13, 7, 0), 17, 80, tz=5.5)
    maha, bhukti = c.dasha_at(datetime(1968, 6, 1), 2)
    assert (maha.lord, bhukti.lord) == ("Sun", "Saturn")
    assert abs((bhukti.start.replace(tzinfo=None) - datetime(1968, 5, 18)).days) <= 7
    assert [p.lord for p in c.dasha_at(day, 3)] == ["Sun", "Saturn", "Rahu"]
    # p. 195: retirement about 21 March 1980, Jupiter > Saturn > Ketu
    assert sun_at(1980, 3, 21, 18, 0) == ("Jupiter", "Saturn", "Ketu")


def test_published_retrograde_verdict():
    """A. Dutta, Lecture Note, example 2: "Am I pregnant?", number 248, 15 April
    2007, 7:16 pm, Hyderabad. The 5th cusp's sub lord Mercury is in the star of
    Saturn, which is retrograde. His answer: not pregnant."""
    c = KPChart.horary(248, datetime(2007, 4, 15, 19, 16), 17 + 25 / 60, 78 + 27 / 60, tz=5.5)
    p = c.promise("childbirth")
    assert (p.csl, p.csl_star_lord, c.planets["Saturn"].retrograde) == ("Mercury", "Saturn", True)
    assert not p.promised and p.retro_block and c.verdict("childbirth").startswith("No.")
    assert c.periods("childbirth") == []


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
    points += [r["start"] for r in kp.build_horary_249()]            # the boundaries,
    points += [r["end"] - 2e-7 for r in kp.build_horary_249()]       # and just before them
    for lon in points:
        c = resolve_lords(lon)
        assert (c.star_lord, c.sub_lord, c.sub_sub_lord) == exact_lords(Fraction(lon)), lon


def test_angles_typed_from_a_book():
    """Every division begins at a whole second of arc. As a float such an angle
    is often a hair too low (3 deg 40 min is 11/3) and must still count."""
    low = 0
    for row in kp.build_horary_249():
        want = row["sign_lord"], row["star_lord"], row["sub_lord"]
        seconds = round(row["start"] * 3600)
        d, m, s = seconds // 3600, seconds // 60 % 60, seconds % 60
        for typed in (d + m / 60 + s / 3600, d // 30 * 30 + (d % 30 + m / 60 + s / 3600),
                      seconds / 3600, round(seconds / 3600, 9)):
            low += Fraction(typed) < Fraction(seconds, 3600)
            assert lords(typed) == want, (d, m, s)
            assert resolve_lords(typed).nak_pada == resolve_lords(row["start"]).nak_pada
    assert low > 200
    moon = [KPChart(BIRTH, *DELHI, tz=5.5).planets["Moon"].longitude]
    for lon in moon + [40 - 5e-10, 360 - 5e-10, 0.0]:        # the dasha starts with the same star
        lord, elapsed, _years = kd._moon_balance(lon)
        assert lord == resolve_lords(lon).star_lord and (elapsed == 0 or lon in moon)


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


def test_rahu_and_ketu_act_for():
    ahead = dict(Mars=(3, 6, 7), Jupiter=(4, 6, 8), Saturn=(2, 6, 9))     # signs further on
    for c in some_charts(200):
        sign = {n: int(p.longitude // 30) for n, p in c.planets.items()}
        for node in ("Rahu", "Ketu"):
            want = {c.planets[node].chain.sign_lord}
            for n in YEARS:
                if n in ("Rahu", "Ketu"):
                    continue
                gap = abs(c.planets[n].longitude - c.planets[node].longitude)
                if sign[n] == sign[node] and gap <= 10 / 3:
                    want.add(n)
                if (sign[node] - sign[n]) % 12 in ahead.get(n, (6,)):
                    want.add(n)
            acts = c.acts_for(node)
            assert {n for n, _why in acts} == want and len(acts) == len(want)
            houses = {h for n in want for h in range(1, 13)
                      if c.planets[n].house == h or c.cusps[h].chain.sign_lord == n}
            assert houses <= set(c.signifies(node))


def test_one_rule_for_what_a_planet_signifies():
    """As the deciding sub lord, or as the sub lord of that one, a planet
    signifies the houses signifies() gives, also through Rahu and Ketu."""
    through_star = 0
    for c in some_charts(80):
        for event, f in EVENT_FORMULAS.items():
            p = c.promise(event)
            assert p.csl_signifies == c.signifies(p.csl)
            its_sub = c.planets[p.csl].chain.sub_lord
            houses = set(c.signifies(its_sub))
            helps, hurts = houses & set(f.group), houses & set(f.negating)
            assert p.gatekeeper == ("denies" if hurts and not helps else
                                    "supports" if helps and not hurts else "neutral")
            through_star += c.planets[its_sub].chain.star_lord in ("Rahu", "Ketu")
    assert through_star > 50


def test_table_without_the_nodes_acting():
    for c in some_charts(100):
        for house in range(1, 13):
            s = c.significators(house)
            occupants = {n for n, p in c.planets.items() if p.house == house}
            owner = c.cusps[house].chain.sign_lord
            star = {n: p.chain.star_lord for n, p in c.planets.items()}
            plain = dict(A={n for n in star if star[n] in occupants}, B=occupants,
                         C={n for n in star if star[n] == owner}, D={owner})
            for level, want in plain.items():
                names = getattr(s, level)
                assert set(names) - set(s.through_nodes.get(level, [])) == want
                assert set(getattr(s.plain(), level)) == want
                assert len(names) == len(set(names))
            ranked = s.ranked()
            assert len(ranked) == len(set(ranked))


def test_ruling_planets_in_order_of_strength():
    for c in some_charts(100):
        rp = c.ruling_planets()
        lagna, moon = c.cusps[1].chain, c.planets["Moon"].chain
        five = [lagna.star_lord, lagna.sign_lord, moon.star_lord, moon.sign_lord, rp.day_lord]
        assert rp.ordered[:len(set(five))] == sorted(set(five), key=five.index)
        assert rp.ordered[len(set(five)):] == list(rp.node_agents)
        for node in ("Rahu", "Ketu"):
            linked = {n for n, _why in c.acts_for(node)} | {c.planets[node].chain.star_lord}
            assert (node in rp.ordered) == (node in five or bool(linked & set(five)))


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


@pytest.mark.parametrize("event, year, significators", [("career_service", 2032, 9),
                                                         ("love_marriage", 2027, 8)])
def test_transit_windows_minute_by_minute(event, year, significators):
    """Every ten minutes of a year: is the moment in a window exactly when the
    rule, applied to that moment alone, says so?"""
    c = KPChart(BIRTH, 40.71, -74.01, tz="America/New_York")
    start, end = datetime(year, 6, 13), datetime(year + 1, 6, 13)
    signify = {p for h in EVENT_FORMULAS[event].group for p in c.significators(h).ranked()}
    assert len(signify) == significators
    sun, moon = c.sun_windows(event, start, end), c.moon_windows(event, start, end)
    assert sun and moon and {w.quality for w in moon} == {"strong", "moderate"}
    assert {w.start.utcoffset() for w in moon} == {timedelta(hours=-5), timedelta(hours=-4)}
    edge = timedelta(seconds=2)
    t = c._local(c._to_utc(start))
    checked = 0
    while t < c._local(c._to_utc(end)):
        running = {p.lord for p in c.dasha_at(t, 4)}
        jd = kp.julian_day(*t.astimezone(timezone.utc).timetuple()[:6], 0)
        s, m = lords(kp.sun_longitude(jd)), lords(kp.moon_longitude(jd))
        ok = running <= signify
        want_sun = ok and set(s) <= running
        want_moon = ok and ("strong" if want_sun and set(m[1:]) <= running else
                            "moderate" if set(m) <= running and not want_sun else None)
        if not any(abs(t - x) < edge for w in sun + moon for x in (w.start, w.end)):
            got_sun = [w for w in sun if w.start <= t < w.end]
            got = [w for w in moon if w.start <= t < w.end]
            assert bool(got_sun) == want_sun and len(got_sun) <= 1, t
            assert ([w.quality for w in got] == [want_moon]) if want_moon else not got, t
            assert all((w.sign_lord, w.star_lord, w.sub_lord) == m for w in got), t
            checked += 1
        t = c._local(c._to_utc(t) + timedelta(minutes=10))
    assert checked > 50000


def test_no_transit_windows_without_a_promise():
    seen = 0
    for c in some_charts(30):
        for event in EVENT_FORMULAS:
            if not c.promise(event).promised:
                seen += 1
                assert c.moon_windows(event, datetime(2040, 1, 1), datetime(2040, 3, 1)) == []
    assert seen


# ---- how exact must the birth time be? --------------------------------------
def test_time_margins():
    for c in some_charts(25, seed=12):
        for house, (earlier, later) in c.time_margins().items():
            now = c.cusps[house].chain
            for way, margin in ((-1, earlier), (1, later)):
                if margin >= timedelta(hours=1):
                    continue
                inside, outside = (
                    KPChart(c.when + way * (margin + timedelta(seconds=x)), c.latitude,
                            c.longitude).cusps[house].chain for x in (-2, 2))
                assert (now.nakshatra, now.sub_lord) != (outside.nakshatra, outside.sub_lord)
                if margin > timedelta(seconds=2):
                    assert (now.nakshatra, now.sub_lord) == (inside.nakshatra, inside.sub_lord)


# ---- horary -----------------------------------------------------------------
def test_horary():
    when = datetime(2026, 12, 23, 15, 6, tzinfo=ZoneInfo("Asia/Kolkata"))
    natal = KPChart(when, *DELHI)
    rows = kp.build_horary_249()
    for number, row in enumerate(rows, 1):
        c = KPChart.horary(number, when, *DELHI)
        asc = c.cusps[1].chain
        assert asc.longitude == row["start"]
        assert (asc.sign_lord, asc.star_lord, asc.sub_lord) == \
            (row["sign_lord"], row["star_lord"], row["sub_lord"])
        # the 7th cusp is exactly opposite: often on a boundary itself
        seventh = (Fraction(round(row["start"] * 9), 9) + 180) % 360
        assert (c.cusps[7].chain.star_lord, c.cusps[7].chain.sub_lord) == exact_lords(seventh)[:2]
        assert {n: p.longitude for n, p in c.planets.items()} == \
               {n: p.longitude for n, p in natal.planets.items()}
    for bad in (0, 250):
        with pytest.raises(ValueError):
            KPChart.horary(bad, when, *DELHI)
    with pytest.raises(ValueError, match="horary"):
        natal.verdict("marriage")


def houses_when_it_rises(degree, jd, place):
    """The houses of the moment a degree rises: follow the sky from the question
    on in steps of 20 minutes until it has, then narrow that step down."""
    def past(t):
        return (kp._houses(t, *place)[0] - degree + 180) % 360 - 180
    step = 1 / 72
    while not (past(jd) <= 0 < past(jd + step) < 90):
        jd += step
    lo, hi = jd, jd + step
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if past(mid) <= 0 else (lo, mid)
    return kp._houses(hi, *place)


def same_houses(got, want, arcsec=1.0):       # nutation and ayanamsa move a little in a day
    return all(abs((a - b + 180) % 360 - 180) * 3600 < arcsec for a, b in zip(got, want))


def test_houses_of_all_249_numbers():
    rnd = random.Random(8)
    for _ in range(4):
        place = rnd.uniform(-50, 55), rnd.uniform(-180, 180)
        when = datetime(rnd.randint(1970, 2040), rnd.randint(1, 12), 9, rnd.randint(0, 23), 40)
        for number in range(1, 250):
            c = KPChart.horary(number, when, *place, tz=5.5)
            got = [c.cusps[h].longitude for h in range(1, 13)]
            assert same_houses(got, houses_when_it_rises(got[0], c.jd, place)), (number, when, place)


def test_houses_of_a_number_close_to_the_rising_degree():
    """Up to 0.2.0 a number whose ascendant had just risen could get the houses of
    another one, two to three and a half degrees away."""
    rnd = random.Random(9)
    for _ in range(150):
        place = rnd.uniform(-60, 60), rnd.uniform(-180, 180)
        jd = rnd.uniform(2440000, 2470000)
        kp._setup()
        now = kp._houses(jd, *place)
        assert same_houses(horary.cusps_for_ascendant(now[0], *place, jd), now, 1e-5)
        for off in (-3, -1.5, -0.9, -0.3, -0.01, 0.01, 0.3, 0.9, 1.5, 3):
            got = horary.cusps_for_ascendant(now[0] + off, *place, jd)
            assert same_houses(got, houses_when_it_rises(got[0], jd, place)), (off, jd, place)
    c = KPChart.horary(212, datetime(2026, 12, 24, 10, 30), 12.9716, 77.5946, tz=5.5)
    assert [(h, round(c.cusps[h].longitude, 4), c.cusps[h].chain.sub_lord) for h in (2, 5, 10)] \
        == [(2, 341.1153, "Moon"), (5, 68.2409, "Rahu"), (10, 222.2277, "Mars")]


def test_retrograde_rule_of_horary():
    def tropical(name, jd):
        return swe.calc_ut(jd, getattr(swe, name.upper()), swe.FLG_SWIEPH | swe.FLG_TRUEPOS)[0][0]

    def moves(name, jd):                                   # over four minutes
        a, b = (tropical(name, jd + x) for x in (-0.0015, 0.0015))
        return (b - a + 180) % 360 - 180

    def jd_of(t):
        u = t.astimezone(timezone.utc)
        return swe.julday(u.year, u.month, u.day, u.hour + u.minute / 60 + u.second / 3600)
    rnd = random.Random(3)
    failed = delayed = 0
    for _ in range(150):
        when = datetime(rnd.randint(2000, 2040), rnd.randint(1, 12), rnd.randint(1, 28),
                        rnd.randint(0, 23), rnd.randint(0, 59))
        c = KPChart.horary(rnd.randint(1, 249), when, *DELHI, tz=5.5)
        birth = KPChart(when, *DELHI, tz=5.5)              # the rule is for horary only
        for event, f in EVENT_FORMULAS.items():
            p = c.promise(event)
            assert not birth.promise(event).retro_block and birth.promise(event).not_before is None
            back = {n: n not in ("Rahu", "Ketu") and moves(n, c.jd) < 0
                    for n in (p.csl, p.csl_star_lord)}
            touches = set(f.group) & set(c.signifies(p.csl))
            if back[p.csl_star_lord]:
                failed += 1
                assert not p.promised and p.not_before is None
                assert c.verdict(event).startswith("No.") and c.periods(event) == []
            elif back[p.csl] and p.promised:
                delayed += 1
                direct, past = jd_of(p.turns_direct), jd_of(p.not_before)
                assert moves(p.csl, direct - 0.2) < 0 < moves(p.csl, direct + 0.2)
                day = c.jd                                 # when had it turned back?
                while moves(p.csl, day) < 0:
                    day -= 0.02
                off = (tropical(p.csl, past) - tropical(p.csl, day) + 180) % 360 - 180
                assert direct < past and abs(off) < 0.02
                assert "after a delay" in c.verdict(event)
                # one date, in the chart's own time zone, wherever it is given
                assert f"{p.not_before:%d %b %Y}" in c.verdict(event) and "20" not in p.note
                assert all(w.start >= p.not_before for w in c.periods(event))
            else:
                assert not p.retro_block and p.not_before is None
                assert touches or not p.promised
    assert failed > 50 and delayed > 50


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
