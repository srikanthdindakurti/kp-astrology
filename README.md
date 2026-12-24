# kp-astrology

KP (Krishnamurti Paddhati) astrology calculations for Python: sub lords, cuspal
sub lords, significators, ruling planets, Vimshottari dasha, horary, and the
timing of events by dasha and by the transits of the Sun and the Moon.

It follows one method, Krishnamurti's own, and is
[checked against examples printed in his Readers](#checked-against-printed-examples).

It runs offline, with the Swiss Ephemeris data for 1800 to 2399 included.

```
pip install kp-astrology
```

New here? Start with the
[examples](https://github.com/srikanthdindakurti/kp-astrology/blob/main/EXAMPLES.md),
short programs to copy and change.

## Use

```python
from datetime import datetime
from kp_astrology import KPChart

chart = KPChart(datetime(1990, 8, 15, 10, 30), 28.6139, 77.2090, tz="Asia/Kolkata")

chart.planets["Moon"].chain.star_lord      # 'Moon'
chart.cusps[7].chain.sub_lord              # 'Saturn'
chart.significators(7).ranked()            # planets signifying house 7, strongest first
chart.signifies("Venus")                   # houses Venus signifies
chart.acts_for("Rahu")                     # planets Rahu acts for, and why
chart.ruling_planets().ordered             # strongest first
chart.time_margins()[7]                    # how much earlier or later the birth could be
                                           # before the 7th cusp's sub lord changes

chart.dasha(depth=2)                       # mahadashas with their bhuktis
chart.dasha_at(datetime(2026, 12, 23))     # running maha, bhukti, antara, sukshma
```

Is a matter promised, and when?

```python
chart.promise("career_service").strength                       # 'partial'

for p in chart.periods("career_service", start=datetime(2026, 12, 23)):
    print(p.start.date(), p.end.date(), p.maha, p.bhukti, p.antara, p.score)

# within a period: the days of the Sun and the hours of the Moon
chart.sun_windows("career_service", datetime(2027, 1, 1), datetime(2027, 12, 31))
chart.moon_windows("career_service", datetime(2032, 6, 13), datetime(2032, 7, 31))
```

Matters built in: `marriage`, `love_marriage`, `childbirth`, `career_service`,
`career_business`, `promotion`, `wealth`, `higher_education`, `foreign_travel`,
`property`, `good_health`, `litigation_win`, `spiritual`. For your own grouping
of houses:

```python
from kp_astrology import EventFormula
chart.promise(EventFormula("Buying land", primary=4, supporting=[11, 12], negating=[3, 10]))
```

Horary, by number from 1 to 249:

```python
question = KPChart.horary(248, datetime(2007, 4, 15, 19, 16), 17.4167, 78.45, tz=5.5)
question.verdict("childbirth")
# 'No. The deciding sub lord, Mercury, is in the star of Saturn, which is retrograde. ...'
question.promise("childbirth")             # the same with its details
```

Only the lords of a longitude, here Pisces 26°06'40": `resolve_lords(330 + 26 + 6/60 + 40/3600)`.
Everything as plain data: `chart.to_dict()`. In the terminal:

```
python -m kp_astrology 1990-08-15 10:30 28.6139 77.2090 --tz Asia/Kolkata
```

## The method

| Point | Here |
|---|---|
| Ayanamsa | Krishnamurti's original (Swiss Ephemeris `SIDM_KRISHNAMURTI`) |
| Houses | Placidus, for the geographic latitude; not available inside the polar circles |
| Positions | True (geometric), as in Jagannatha Hora |
| Rahu and Ketu | Mean node |
| Dasha year | 365.25 days |
| Rahu and Ketu act for | The lord of their sign, the planets aspecting them (counted from sign to sign), and planets in the same sign within 3°20', all together. They take the houses those planets occupy and own |
| Significators | Four levels, A to D. `.through_nodes` names those present only because Rahu or Ketu acts for another planet; `.plain()` is the table without them |
| Ruling planets | Lagna star lord, Lagna sign lord, Moon star lord, Moon sign lord, day lord, in that order of strength; then Rahu or Ketu when acting for one of them |
| Day lord | From sunrise (centre of the disc) to the next sunrise |
| Horary ascendant | The beginning of the number's division |
| Retrograde planets | In horary: a sub lord in the star of a retrograde planet means no; a sub lord itself retrograde means a delay, until it is direct and has passed the point where it turned back. In a birth chart: not considered |
| Transits | The Sun, and the Moon, at points whose sign, star and sub lords are lords of the running period |

The promise follows the cuspal sub lord. Three things are this package's own and
not Krishnamurti's: the grades of a promise (`strong`, `partial`, `weak`), the
**scores** of the periods, which only rank them against each other, and the
grading of Moon windows into `strong` (the Sun is at such a point too) and
`moderate`.

## Checked against printed examples

These are part of the tests.

| Source | Printed | Here |
|---|---|---|
| Krishnamurti, Reader III, pp. 368-372: number 145, 23 July 1970 | Ascendant Libra 29°26'40"; the houses of all nine planets; the 11th cusp's sub lord; the ruling planets, with Rahu for Jupiter and Saturn | The same, but for one: he names Uttara Bhadrapada as the rising star, which at the time he gives had passed 28 minutes before |
| Reader III, pp. 366-368: number 150, 14 August 1970 | Five ruling planets; seven sub lords; the Sun's point on 7 September 1970 | The same |
| Reader III, p. 492: number 206 | Ascendant Capricorn 26°06'40" | The same |
| Reader III, pp. 374-377: a transfer on 27 February 1969 | The Sun in Saturn's sign, Rahu's star, Ketu's sub | The same |
| Reader III, p. 195: retirement about 21 March 1980 | The Sun in Jupiter's sign, Saturn's star, Ketu's sub | The same |
| A. Dutta, *Lecture Note on Krishnamurti Paddhati*: number 248, 15 April 2007 | "Am I pregnant?" No: the sub lord is in the star of a retrograde planet | The same |

Found a printed KP chart that this package does not reproduce? Please open an
[issue](https://github.com/srikanthdindakurti/kp-astrology/issues/new/choose) with the
source and page.

The other tests compare results with references worked out separately from the
package:

- star, sub and sub-sub lords against exact fractions, on every one of the 249
  boundaries and 20,000 other points
- Placidus cusps against the definition of the system
- horary houses, for all 249 numbers, against the moment that degree really rises
- the day lord against a list of sunrises, for 400 places and times worldwide
- the house table against the planet view: they must always agree
- the retrograde rule against the planets' motion, for 150 random questions
- transit windows against the rule applied every ten minutes, over two years
- several threads at once, and other code in the same program using another ayanamsa

For a test birth, all nine positions agreed with Jagannatha Hora 8.0 to within
about 1.4 arcseconds.

If the ephemeris files cannot be used, for example for a date outside 1800 to
2399, you get an `EphemerisWarning` rather than slightly different numbers in
silence.

None of this shows that the predictions come true; it shows that the method is
applied as written.

## Installing on Windows

`pyswisseph`, which this needs, currently has ready-made Windows files for Python
3.10 and 3.11. On newer versions `pip` has to compile it, which needs the
Microsoft C++ Build Tools.

## Licence

[AGPL-3.0](LICENSE), because it builds on the Swiss Ephemeris. If you use this
package in a public website or app, the AGPL requires you to offer its users the
source code. See [NOTICE](NOTICE) for credits.

Astrology is not a scientifically validated method of prediction. This package is
for study, education and entertainment.

It is the engine behind [Serenity](https://github.com/srikanthdindakurti/serenity).
